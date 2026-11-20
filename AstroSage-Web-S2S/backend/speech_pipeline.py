"""Clause & sentence queue: text keeps streaming while one worker renders speech in order."""
import asyncio
from contextlib import aclosing
import re
from services.emotion_engine import classify_docent_emotion, extract_inline_directives, map_response_tone


_SHORT_INTERJECTION_RE = re.compile(
    r'^(?:whoa|wow|oh|ah|hmm|aha|hey|wait|seriously|look|man|gosh|honestly)\b[^.!?]*[!?]$',
    re.I,
)


def _is_mergeable_interjection(sentence: str) -> bool:
    return len(sentence.split()) <= 4 and len(sentence) <= 32 and bool(_SHORT_INTERJECTION_RE.match(sentence))


_ABBREV_RE = re.compile(r'\b(?:Dr|Mr|Ms|Mrs|Prof|e\.g|i\.e)\.\s*$', re.I)


def _find_sentence_end(text: str) -> int | None:
    """Return slice index after a valid sentence terminator, skipping abbreviations."""
    offset = 0
    while match := re.search(r'[.!?](?:[\"\u201d])?\s+', text[offset:]):
        end = offset + match.end()
        prefix = text[:end]
        if _ABBREV_RE.search(prefix):
            later = re.search(r'[.!?]\s+', text[end:])
            if later is None:
                return None
            return end + later.end()
        return end
    return None


def _find_clause_end(text: str, min_words: int = 5) -> int | None:
    """Return slice index after a natural clause boundary once min_words have accumulated."""
    for match in re.finditer(r'[,;:\u2014\u2013]\s+', text):
        end = match.end()
        if len(text[:end].split()) >= min_words:
            return end
    return None


def take_sentences(buffer, final=False):
    sentences = []
    # Require whitespace after punctuation, so decimal numbers stay intact.
    # Protect common astronomy abbreviations that can occur in spoken answers.
    while (end := _find_sentence_end(buffer)) is not None:
        sentence, buffer = buffer[:end].strip(), buffer[end:]
        if sentence:
            sentences.append(sentence)
    if final and buffer.strip():
        sentences.append(buffer.strip())
        buffer = ''
    return sentences, buffer


def take_clauses(buffer, final=False, first_chunk=False):
    """Extract spoken clauses early for low-latency streaming TTS while preserving prosody."""
    clauses = []
    early = first_chunk
    while True:
        sent_end = _find_sentence_end(buffer)
        clause_end = _find_clause_end(buffer, min_words=5 if early else 14)
        if sent_end is not None and (clause_end is None or sent_end <= clause_end):
            end = sent_end
        elif clause_end is not None:
            end = clause_end
            early = False
        else:
            break
        piece, buffer = buffer[:end].strip(), buffer[end:]
        if piece:
            clauses.append(piece)
            early = False
    if final and buffer.strip():
        clauses.append(buffer.strip())
        buffer = ''
    return clauses, buffer


async def _speak_with_emotion(tts, sentence, active_emotion):
    if getattr(tts, 'supports_emotion', False) and active_emotion:
        return await tts.generate_audio(sentence, emotion=active_emotion)
    return await tts.generate_audio(sentence)


async def stream_answer(
    chunks,
    tts,
    send_json,
    send_audio,
    emotion=None,
    on_directive=None,
    user_text="",
    visual=None,
    callout=None,
    auto_tone=False,
    clause_flush=None,
):
    """Stream text immediately, flush opening clauses for low latency, and auto-map tones."""
    queue = asyncio.Queue(maxsize=16)
    state = {'emotion': emotion, 'explicit_tag': False, 'last_emitted_emotion': None}
    has_stream_audio = getattr(tts, 'supports_streaming', False) is True and callable(getattr(tts, 'stream_audio', None))
    tts_prefers_clause = getattr(tts, 'prefers_clause_flush', True) is not False
    use_clause_flush = (has_stream_audio and tts_prefers_clause) if clause_flush is None else bool(clause_flush)

    async def speak():
        while (item := await queue.get()) is not None:
            sentence, sent_emotion = item
            if has_stream_audio:
                supports_emo = getattr(tts, 'supports_emotion', False) is True
                gen = (
                    tts.stream_audio(sentence, emotion=sent_emotion)
                    if supports_emo and sent_emotion
                    else tts.stream_audio(sentence)
                )
                async with aclosing(gen):
                    async for pcm_chunk in gen:
                        if pcm_chunk:
                            await send_audio(pcm_chunk)
            else:
                audio = await _speak_with_emotion(tts, sentence, sent_emotion)
                if audio:
                    await send_audio(audio)

    async def resolve_sentence_emotion(sentence: str) -> str:
        if state['explicit_tag'] and state['emotion']:
            return state['emotion']
        if auto_tone:
            mapped = map_response_tone(user_text, sentence, visual=visual, callout=callout)
            tone_id = mapped['id']
            if on_directive is not None and tone_id != state['last_emitted_emotion']:
                state['last_emitted_emotion'] = tone_id
                await on_directive(tone_id, None)
            return tone_id
        return state['emotion'] or classify_docent_emotion(user_text, sentence)['id']

    async def emit_text(piece):
        nonlocal buffer
        if not piece:
            return
        cleaned, emotion_tag, point_tag = extract_inline_directives(piece)
        if emotion_tag:
            state['emotion'] = emotion_tag
            state['explicit_tag'] = True
        if (emotion_tag or point_tag) and on_directive is not None:
            if emotion_tag:
                state['last_emitted_emotion'] = emotion_tag
            await on_directive(emotion_tag, point_tag)
        cleaned = re.sub(r'<\|.*?\|>|[*#`_~]', '', cleaned)
        if not cleaned:
            return
        await send_json({'type': 'transcript_chunk', 'text': cleaned})
        buffer += cleaned
        if use_clause_flush:
            sentences, buffer = take_clauses(buffer, first_chunk=not state.get('flushed_first'))
        else:
            sentences, buffer = take_sentences(buffer)
        while len(sentences) >= 2 and _is_mergeable_interjection(sentences[0]):
            sentences[0] = f"{sentences[0]} {sentences[1]}"
            del sentences[1]
        if len(sentences) == 1 and _is_mergeable_interjection(sentences[0]):
            # Merge single short exclamation into the next sentence for natural pacing.
            buffer = f"{sentences[0]} {buffer}".lstrip()
            sentences = []
        if sentences:
            state['flushed_first'] = True
        for sentence in sentences:
            turn_emotion = await resolve_sentence_emotion(sentence)
            await queue.put((sentence, turn_emotion))

    buffer = ''
    tag_hold = ''

    async def produce():
        nonlocal buffer, tag_hold
        await send_json({'type': 'transcript_start', 'role': 'assistant'})
        async for chunk in chunks:
            if not chunk:
                continue
            work = tag_hold + chunk
            tag_hold = ''
            # Hold only potential incomplete [emotion:...] / [point:...] tags at the end of a chunk.
            open_idx = work.rfind('[')
            close_idx = work.rfind(']')
            if open_idx > close_idx and len(work) - open_idx <= 36:
                tail = work[open_idx:]
                if open_idx == 0 or tail.lower().startswith(('[e', '[p', '[')):
                    tag_hold = tail
                    work = work[:open_idx]
            if work:
                await emit_text(work)
        if tag_hold:
            leftover = tag_hold
            tag_hold = ''
            await emit_text(leftover)
        sentences, _ = take_sentences(buffer, final=True)
        while len(sentences) >= 2 and _is_mergeable_interjection(sentences[0]):
            sentences[0] = f"{sentences[0]} {sentences[1]}"
            del sentences[1]
        for sentence in sentences:
            turn_emotion = await resolve_sentence_emotion(sentence)
            await queue.put((sentence, turn_emotion))
        await send_json({'type': 'transcript_end'})
        await queue.put(None)

    async with asyncio.TaskGroup() as group:
        group.create_task(speak())
        group.create_task(produce())
    await send_json({'type': 'audio_done'})
