"""Sentence queue: text keeps streaming while one worker renders speech in order."""
import asyncio
import re


def take_sentences(buffer, final=False):
    sentences = []
    # Require whitespace after punctuation, so decimal numbers stay intact.
    # Protect common astronomy abbreviations that can occur in spoken answers.
    while match := re.search(r'[.!?](?:[\"\u201d])?\s+', buffer):
        end = match.end()
        prefix = buffer[:end]
        if re.search(r'\b(?:Dr|Mr|Ms|Mrs|Prof|e\.g|i\.e)\.\s*$', prefix, re.I):
            later = re.search(r'[.!?]\s+', buffer[end:])
            if later is None:
                break
            end += later.end()
        sentence, buffer = buffer[:end].strip(), buffer[end:]
        if sentence:
            sentences.append(sentence)
    if final and buffer.strip():
        sentences.append(buffer.strip())
        buffer = ''
    return sentences, buffer


async def stream_answer(chunks, tts, send_json, send_audio):
    """Propagate failures and cancel both sides together; no orphaned speech."""
    queue = asyncio.Queue(maxsize=16)
    async def speak():
        while (sentence := await queue.get()) is not None:
            audio = await tts.generate_audio(sentence)
            if audio:
                await send_audio(audio)

    async def produce():
        buffer = ''
        await send_json({'type': 'transcript_start', 'role': 'assistant'})
        async for chunk in chunks:
            chunk = re.sub(r'<\|.*?\|>|[*#`_~]', '', chunk)
            if not chunk:
                continue
            await send_json({'type': 'transcript_chunk', 'text': chunk})
            buffer += chunk
            sentences, buffer = take_sentences(buffer)
            for sentence in sentences:
                await queue.put(sentence)
        sentences, _ = take_sentences(buffer, final=True)
        for sentence in sentences:
            await queue.put(sentence)
        await send_json({'type': 'transcript_end'})
        await queue.put(None)

    async with asyncio.TaskGroup() as group:
        group.create_task(speak())
        group.create_task(produce())
    await send_json({'type': 'audio_done'})
