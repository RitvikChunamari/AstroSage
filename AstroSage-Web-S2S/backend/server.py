import os
import sys
import io
import re
import json
import inspect
import asyncio
import hashlib
import ssl
import urllib.parse
import urllib.request
from collections import OrderedDict
from pathlib import Path
from threading import Lock

_WIN_DLL_HANDLES = []


def _register_windows_dll_dirs():
    """Ensure bundled VC++, ONNX Runtime, CTranslate2, and eSpeak DLLs resolve on clean Windows PCs."""
    if sys.platform != "win32" or not hasattr(os, "add_dll_directory"):
        return
    py_root = Path(sys.executable).resolve().parent
    site_packages = py_root / "Lib" / "site-packages"
    runtime_root = py_root.parent
    candidates = [
        py_root,
        py_root / "DLLs",
        runtime_root / "ollama" / "lib" / "ollama" / "vulkan",
        runtime_root / "ollama" / "lib" / "ollama",
        site_packages / "espeakng_loader",
        site_packages / "onnxruntime" / "capi",
        site_packages / "ctranslate2",
        site_packages / "_soundfile_data",
    ]
    for folder in candidates:
        if folder.is_dir():
            try:
                _WIN_DLL_HANDLES.append(os.add_dll_directory(str(folder)))
            except OSError:
                pass


_register_windows_dll_dirs()
import numpy as np
import random
import certifi
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Response, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from stt import recognize_audio, warmup_stt
from speech_detection import StreamingSileroVAD, is_complete_spoken_turn
from llm import AstroSageLLM, format_exhibit_context, is_interactive_llm_busy
from tts import ProfessionalTTS, create_tts_engine
from services.emotion_engine import classify_docent_emotion, list_emotion_profiles, map_response_tone, normalize_emotion_id
from services.voice_characters import get_voice_character, list_voice_characters, normalize_character_id
from visuals.annotations import enrich_visual_with_regions, resolve_visual_callout
from speech_pipeline import stream_answer
from concurrent.futures import ThreadPoolExecutor
import logging
import time
from visuals.library import resolve_space_visual, resolve_contextual_visual
from services.semantic_cache import SemanticCosmologyCache
from services.harvester import DailyKnowledgeHarvester
from services.model_updater import AstroSageModelUpdater
from services.deepdive_data import get_deep_dive_topics, get_deep_dive_topic

from trivia.bank import TriviaBank
from trivia.session import TriviaSession
from trivia.tokens import TokenManager
from speech_samples import router as speech_samples_router

app = FastAPI(title="AstroSage S2S Backend")
app.include_router(speech_samples_router)

token_manager = TokenManager()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize engines
tts = create_tts_engine()


async def _invoke_stream_answer(
    fn,
    chunks,
    tts_engine,
    send_event,
    send_audio,
    emotion=None,
    on_directive=None,
    user_text="",
    visual=None,
    callout=None,
    auto_tone=False,
):
    """Pass emotion/directive/auto_tone hooks only when supported by the target callable."""
    target_fn = getattr(fn, "side_effect", None)
    if not callable(target_fn):
        target_fn = fn
    try:
        params = inspect.signature(target_fn).parameters
    except (TypeError, ValueError):
        params = {}
    kwargs = {}
    if "emotion" in params:
        kwargs["emotion"] = emotion
        kwargs["on_directive"] = on_directive
    if "auto_tone" in params:
        kwargs["user_text"] = user_text
        kwargs["visual"] = visual
        kwargs["callout"] = callout
        kwargs["auto_tone"] = auto_tone
    if kwargs:
        return await fn(chunks, tts_engine, send_event, send_audio, **kwargs)
    return await fn(chunks, tts_engine, send_event, send_audio)
stt_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="transcription")


def ensure_stt_executor() -> ThreadPoolExecutor:
    """Return an active STT executor, recreating it if a prior lifespan shut it down."""
    global stt_executor
    if stt_executor is None or getattr(stt_executor, "_shutdown", False):
        stt_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="transcription")
    return stt_executor
semantic_cache = SemanticCosmologyCache()
harvester = DailyKnowledgeHarvester()
model_updater = AstroSageModelUpdater()
trivia_bank = TriviaBank()
daily_task = None
stt_warmup_task = None
llm_warmup_task = None
MIN_STOCKED_TRIVIA = int(os.getenv("ASTROSAGE_MIN_STOCKED_TRIVIA", "40"))


async def run_background_refresh_once() -> bool:
    await harvester.harvest_all(semantic_cache)
    if len(trivia_bank.all()) >= MIN_STOCKED_TRIVIA or is_interactive_llm_busy():
        return False
    await trivia_bank.replenish(harvester.items)
    return True


async def daily_discoveries():
    while True:
        try:
            await run_background_refresh_once()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logging.getLogger("uvicorn.error").warning("Daily discovery refresh failed: %s", exc)
        await asyncio.sleep(24 * 60 * 60)


async def _warmup_llm_background():
    try:
        await AstroSageLLM().warmup("experienced_astrophysicist")
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logging.getLogger("uvicorn.error").warning("AI warmup unavailable; offline trivia remains available: %s", exc)


@app.on_event("startup")
async def startup_event():
    ensure_stt_executor()
    global daily_task, stt_warmup_task, llm_warmup_task
    stt_warmup_task = asyncio.create_task(asyncio.to_thread(warmup_stt))
    await tts.initialize()
    llm_warmup_task = asyncio.create_task(_warmup_llm_background())
    daily_task = asyncio.create_task(daily_discoveries())
    asyncio.create_task(model_updater.check_for_updates())

@app.on_event("shutdown")
async def shutdown_event():
    if stt_warmup_task and not stt_warmup_task.done():
        stt_warmup_task.cancel()
        await asyncio.gather(stt_warmup_task, return_exceptions=True)
    if llm_warmup_task and not llm_warmup_task.done():
        llm_warmup_task.cancel()
        await asyncio.gather(llm_warmup_task, return_exceptions=True)
    if daily_task:
        daily_task.cancel()
        await asyncio.gather(daily_task, return_exceptions=True)
    await trivia_bank.close()
    tts.close()
    stt_executor.shutdown(wait=True, cancel_futures=True)

_DEFAULT_OBSERVATION_VISUAL = enrich_visual_with_regions({
    "id": "default_cosmic_cliffs",
    "title": "Cosmic Cliffs",
    "target": "NGC 3324",
    "agency": "NASA / ESA / CSA",
    "observatory": "James Webb Space Telescope",
    "distance": "7,600 light-years",
    "caption": "A landscape of gas and dust at the edge of a stellar nursery. Webb's infrared view reveals stars taking shape within the Carina Nebula.",
    "image_url": "/space-bg.jpg",
    "source_url": "https://science.nasa.gov/asset/webb/cosmic-cliffs-in-the-carina-nebula-nircam-image/",
})


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("[WebSocket] Client connected to AstroSage S2S.")

    current_task = None
    active_visual_task = None
    spec_task = None
    current_turn_id = 0
    llm = AstroSageLLM()
    exhibit_context = None
    current_visual = _DEFAULT_OBSERVATION_VISUAL
    current_callout = None
    emotion_override = None
    manual_voice = False
    pause_mode = "normal"
    allow_barge_in = True
    stream_mode = False
    stream_vad = None
    client_ai_playing = False

    def cancel_visual_task():
        nonlocal active_visual_task
        if active_visual_task and not active_visual_task.done():
            active_visual_task.cancel()
        active_visual_task = None

    def cancel_spec_task():
        nonlocal spec_task
        if spec_task and not spec_task.done():
            spec_task.cancel()
        spec_task = None

    def sync_vad_state():
        if stream_vad is None:
            return
        active_ai = client_ai_playing or (current_task is not None and not current_task.done())
        stream_vad.set_options(
            pause_mode=pause_mode,
            manual=manual_voice,
            ai_speaking=active_ai,
            allow_barge_in=allow_barge_in and not manual_voice,
        )

    async def cancel_active_turn(reason: str = "interrupt"):
        nonlocal current_task, current_turn_id, client_ai_playing
        had_task = current_task is not None and not current_task.done()
        had_ai = had_task or client_ai_playing
        cancelled_id = current_turn_id
        current_turn_id += 1
        client_ai_playing = False
        cancel_spec_task()
        cancel_visual_task()
        if current_task and not current_task.done():
            current_task.cancel()
            await asyncio.gather(current_task, return_exceptions=True)
        current_task = None
        sync_vad_state()
        if had_ai or reason == "explicit":
            await websocket.send_json({"type": "interrupted", "turn_id": cancelled_id, "reason": reason})
        return cancelled_id

    async def execute_query_flow(text: str, turn_id: int, requested_region_id: str = None, click_xy=None):
        try:
            await _execute_query_flow(text, turn_id, requested_region_id=requested_region_id, click_xy=click_xy)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f"[Voice Pipeline Error]: {exc}")
            if turn_id == current_turn_id:
                await websocket.send_json({"type": "error", "message": "Speech generation failed. Please try again.", "turn_id": turn_id})
                await websocket.send_json({"type": "transcript_end", "turn_id": turn_id})
                await websocket.send_json({"type": "audio_done", "turn_id": turn_id})

    async def _execute_query_flow(text: str, turn_id: int, requested_region_id: str = None, click_xy=None):
        nonlocal active_visual_task, current_visual, current_callout
        started = time.perf_counter()
        first_text = first_audio = None
        text_done = None
        history_snapshot = list(getattr(llm, "history", []) or [])
        assistant_chunks = []
        answer_ready = asyncio.Event()
        history_after = []
        callout_sent = False

        exhibit_seed = []
        if exhibit_context:
            exhibit_label = " ".join(
                p for p in (exhibit_context.get("topic_title"), exhibit_context.get("chapter_title")) if p
            ).strip()
            if exhibit_label:
                exhibit_seed = [{"role": "user", "content": exhibit_label}]
        visual_history = history_snapshot + exhibit_seed

        # Synchronously check local catalog visuals (<1ms) so pointing and LLM stay aligned.
        pre_visual = None
        if requested_region_id is None and click_xy is None:
            try:
                pre_visual = await asyncio.to_thread(
                    resolve_contextual_visual, text, visual_history, "", False, True
                )
            except Exception as exc:
                logging.getLogger('uvicorn.error').debug('Fast visual lookup skipped: %s', exc)
            if pre_visual and pre_visual.get("image_url") and turn_id == current_turn_id:
                current_visual = pre_visual
                current_callout = None
                await websocket.send_json({'type': 'media_hud', 'visual': current_visual, 'turn_id': turn_id})

        initial_callout = resolve_visual_callout(
            text, "", current_visual, requested_region_id=requested_region_id, click_xy=click_xy
        )
        if initial_callout and turn_id == current_turn_id:
            current_callout = initial_callout
            callout_sent = True
            await websocket.send_json({'type': 'visual_callout', 'callout': current_callout, 'turn_id': turn_id})

        emotion_profile = map_response_tone(
            text, "", visual=current_visual, callout=current_callout,
            explicit_emotion=emotion_override or "warm_guide",
        )
        if turn_id == current_turn_id:
            await websocket.send_json({
                'type': 'docent_emotion',
                'emotion': emotion_profile,
                'override': emotion_override or 'auto',
                'engine': getattr(tts, 'active_engine', 'qwen3'),
                'turn_id': turn_id,
            })

        visual_setter = getattr(llm, "set_visual_context", None)
        if callable(visual_setter):
            visual_setter(current_visual, current_callout)

        async def handle_directive(emotion_tag, point_tag):
            nonlocal current_callout, callout_sent
            if turn_id != current_turn_id:
                return
            if emotion_tag and not emotion_override:
                updated_emotion = map_response_tone(
                    text, "", visual=current_visual, callout=current_callout, explicit_emotion=emotion_tag
                )
                await websocket.send_json({
                    'type': 'docent_emotion',
                    'emotion': updated_emotion,
                    'override': emotion_override or 'auto',
                    'engine': getattr(tts, 'active_engine', 'qwen3'),
                    'turn_id': turn_id,
                })
            if point_tag:
                pointed = resolve_visual_callout(text, "", current_visual, requested_region_id=point_tag)
                if pointed:
                    current_callout = pointed
                    callout_sent = True
                    await websocket.send_json({'type': 'visual_callout', 'callout': current_callout, 'turn_id': turn_id})

        async def send_event(event):
            nonlocal first_text, text_done
            if turn_id != current_turn_id:
                return
            payload = dict(event)
            payload.setdefault("turn_id", turn_id)
            if payload['type'] == 'transcript_chunk':
                if first_text is None:
                    first_text = time.perf_counter() - started
                chunk_text = payload.get('text')
                if chunk_text:
                    assistant_chunks.append(chunk_text)
            if payload['type'] == 'transcript_end':
                text_done = time.perf_counter() - started
            await websocket.send_json(payload)

        pcm_stream_started = False

        async def send_audio(audio):
            nonlocal first_audio, pcm_stream_started
            if turn_id != current_turn_id:
                return
            if first_audio is None:
                first_audio = time.perf_counter() - started
            if not audio.startswith(b"RIFF") and getattr(tts, "supports_streaming", False) is True:
                if not pcm_stream_started:
                    pcm_stream_started = True
                    sr = getattr(tts, "sample_rate", 32000)
                    await websocket.send_json({
                        "type": "audio_stream_start",
                        "format": "pcm_s16le",
                        "sample_rate": int(sr) if isinstance(sr, int) else 32000,
                        "channels": 1,
                        "turn_id": turn_id,
                    })
            await websocket.send_bytes(audio)

        async def update_visual():
            nonlocal current_visual, current_callout, callout_sent
            sent = bool(pre_visual and pre_visual.get("image_url"))
            if not sent and requested_region_id is None and click_xy is None:
                try:
                    visual = await asyncio.wait_for(
                        asyncio.to_thread(resolve_contextual_visual, text, visual_history, "", False),
                        timeout=8.0,
                    )
                    if visual and visual.get("image_url") and turn_id == current_turn_id:
                        sent = True
                        current_visual = visual
                        await websocket.send_json({'type': 'media_hud', 'visual': current_visual, 'turn_id': turn_id})
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logging.getLogger('uvicorn.error').debug('Visual lookup unavailable: %s', exc)

            if sent or turn_id != current_turn_id:
                return
            try:
                await asyncio.wait_for(answer_ready.wait(), timeout=30.0)
                if turn_id != current_turn_id:
                    return
                assistant_text = "".join(assistant_chunks).strip()
                fallback_vis = await asyncio.wait_for(
                    asyncio.to_thread(
                        resolve_contextual_visual, text, history_after or visual_history, assistant_text, True
                    ),
                    timeout=4.0,
                )
                if fallback_vis and fallback_vis.get("image_url") and turn_id == current_turn_id:
                    current_visual = fallback_vis
                    await websocket.send_json({'type': 'media_hud', 'visual': current_visual, 'turn_id': turn_id})
                    if not callout_sent:
                        fb_callout = resolve_visual_callout(text, assistant_text, current_visual)
                        if fb_callout:
                            current_callout = fb_callout
                            callout_sent = True
                            await websocket.send_json({'type': 'visual_callout', 'callout': current_callout, 'turn_id': turn_id})
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logging.getLogger('uvicorn.error').debug('Aligned visual lookup unavailable: %s', exc)

        # Visual I/O never gates speech response or holds the mic lock after audio_done.
        cancel_visual_task()
        if not (pre_visual and pre_visual.get("image_url")) and requested_region_id is None and click_xy is None:
            active_visual_task = asyncio.create_task(update_visual())
        try:
            # Use only exact curated first-turn answers when not inside a specific exhibit or region click.
            cached = (
                semantic_cache.query_exact(text)
                if (len(history_snapshot) == 1 and not exhibit_context and requested_region_id is None and click_xy is None)
                else None
            )
            if cached:
                async def chunks():
                    yield cached
                await _invoke_stream_answer(
                    stream_answer, chunks(), tts, send_event, send_audio,
                    emotion=emotion_profile['id'], on_directive=handle_directive,
                    user_text=text, visual=current_visual, callout=current_callout,
                    auto_tone=False,
                )
                if isinstance(getattr(llm, "history", None), list):
                    llm.history.extend([{'role': 'user', 'content': text},
                                        {'role': 'assistant', 'content': cached}])
            else:
                wants_recent = bool(re.search(r'\b(latest|recent|new|news|today|discovered|discovery|arxiv|202[4-9])\b', text or '', re.I))
                harvester_context = (harvester.get_recent_context(text) or "") if wants_recent else ""
                exhibit_rag = format_exhibit_context(exhibit_context) if exhibit_context else ""
                context = "\n\n".join(p for p in (exhibit_rag, harvester_context) if p).strip()
                await _invoke_stream_answer(
                    stream_answer, llm.generate_response_stream(text, context),
                    tts, send_event, send_audio,
                    emotion=emotion_profile['id'], on_directive=handle_directive,
                    user_text=text, visual=current_visual, callout=current_callout,
                    auto_tone=False,
                )

            assistant_text = "".join(assistant_chunks).strip()
            if turn_id == current_turn_id and assistant_text:
                if emotion_override:
                    refined_emotion = map_response_tone(
                        text, assistant_text, visual=current_visual, callout=current_callout, explicit_emotion=emotion_override
                    )
                    if refined_emotion['id'] != emotion_profile['id']:
                        await websocket.send_json({
                            'type': 'docent_emotion',
                            'emotion': refined_emotion,
                            'override': emotion_override,
                            'engine': getattr(tts, 'active_engine', 'qwen3'),
                            'turn_id': turn_id,
                        })
                if not callout_sent:
                    post_callout = resolve_visual_callout(text, assistant_text, current_visual)
                    if post_callout:
                        current_callout = post_callout
                        callout_sent = True
                        await websocket.send_json({'type': 'visual_callout', 'callout': current_callout, 'turn_id': turn_id})

            history_after = list(getattr(llm, "history", []) or [])
            logging.getLogger('uvicorn.error').info(
                'Response timing: text=%.2fs audio=%.2fs text_done=%.2fs complete=%.2fs',
                first_text or 0, first_audio or 0, text_done or 0, time.perf_counter() - started,
            )
        finally:
            answer_ready.set()

    async def process_audio_task(audio_data: np.ndarray, manual=False, turn_id: int = 0, prefetched_result=None):
        try:
            if prefetched_result is not None:
                result = prefetched_result
            else:
                result = await asyncio.get_running_loop().run_in_executor(ensure_stt_executor(), recognize_audio, audio_data, manual)
            if turn_id != current_turn_id:
                return
            if not result.text or not result.text.strip():
                await websocket.send_json({'type': 'speech_rejected', 'text': '', 'turn_id': turn_id})
                return
            text = result.text.strip()
            await websocket.send_json({"type": "transcript", "role": "user", "text": text, "turn_id": turn_id})
            await execute_query_flow(text, turn_id)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"[STT Error]: {type(e).__name__}: {e!r}")
            if turn_id == current_turn_id:
                await websocket.send_json({"type": "error", "message": "Voice transcription failed.", "turn_id": turn_id})

    async def _run_speculative_turn(snap_audio, snap_active_idx: int):
        try:
            rec = await asyncio.get_running_loop().run_in_executor(ensure_stt_executor(), recognize_audio, snap_audio, True)
            if rec.status != "accepted" or not is_complete_spoken_turn(rec.text):
                return
            if stream_vad is None or manual_voice or client_ai_playing or (current_task is not None and not current_task.done()):
                return
            commit = stream_vad.commit_speculative_turn(snap_active_idx, min_silence_ms=384)
            if not commit:
                return
            await websocket.send_json({
                "type": "vad_state",
                "state": "speech_end",
                "reason": "smart_turn",
                "turn_id": current_turn_id,
            })
            if current_task and not current_task.done():
                await cancel_active_turn("superseded")
            clip = commit["audio"]
            spawn_turn(lambda tid, a=clip, r=rec: process_audio_task(a, True, tid, prefetched_result=r))
        except asyncio.CancelledError:
            raise
        except Exception:
            return

    def spawn_turn(coro_factory):
        nonlocal current_task, current_turn_id
        current_turn_id += 1
        turn_id = current_turn_id
        task = asyncio.create_task(coro_factory(turn_id))
        current_task = task
        task.add_done_callback(lambda _t: sync_vad_state())
        sync_vad_state()
        return turn_id

    try:
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break
            if "bytes" in message:
                audio_bytes = message["bytes"]
                if stream_mode and stream_vad is not None:
                    if len(audio_bytes) == 0:
                        continue
                    sync_vad_state()
                    events = await asyncio.to_thread(stream_vad.process_pcm16, audio_bytes)
                    saw_speech_end = False
                    for ev in events:
                        ev_type = ev["type"]
                        if ev_type == "speech_start":
                            cancel_spec_task()
                            had_active_ai = client_ai_playing or (current_task is not None and not current_task.done())
                            if had_active_ai and not stream_vad.allow_barge_in:
                                continue
                            if had_active_ai:
                                print("[Barge-in] Streaming VAD detected speech start; cancelling active turn.")
                                await cancel_active_turn("barge_in")
                            await websocket.send_json({
                                "type": "vad_state",
                                "state": "speech_start",
                                "barge_in": bool(ev.get("barge_in") or had_active_ai),
                                "turn_id": current_turn_id,
                            })
                        elif ev_type == "speech_discarded":
                            cancel_spec_task()
                            await websocket.send_json({
                                "type": "vad_state",
                                "state": "speech_discarded",
                                "turn_id": current_turn_id,
                            })
                        elif ev_type == "speech_end":
                            saw_speech_end = True
                            cancel_spec_task()
                            await websocket.send_json({
                                "type": "vad_state",
                                "state": "speech_end",
                                "reason": ev.get("reason", "silence"),
                                "turn_id": current_turn_id,
                            })
                            if current_task and not current_task.done():
                                await cancel_active_turn("superseded")
                            clip = ev["audio"]
                            is_manual = manual_voice or ev.get("reason") == "manual"
                            spawn_turn(lambda tid, a=clip, m=is_manual: process_audio_task(a, m, tid))
                    if (
                        not saw_speech_end
                        and not manual_voice
                        and not client_ai_playing
                        and (current_task is None or current_task.done())
                        and (spec_task is None or spec_task.done())
                    ):
                        snap = stream_vad.take_speculative_snapshot(min_silence_ms=384, min_voiced_frames=8)
                        if snap is not None:
                            snap_audio, snap_active_idx = snap
                            spec_task = asyncio.create_task(_run_speculative_turn(snap_audio, snap_active_idx))
                    continue

                if len(audio_bytes) % 4 or len(audio_bytes) > 16000 * 60 * 4:
                    await websocket.send_json({'type': 'speech_rejected', 'text': '', 'turn_id': current_turn_id})
                    continue
                audio_data = np.frombuffer(audio_bytes, dtype=np.float32)
                if len(audio_data) == 0:
                    continue

                if current_task and not current_task.done():
                    # Half-duplex: ignore unsolicited mic uploads while AI response is in flight
                    continue

                spawn_turn(lambda tid, a=audio_data, m=manual_voice: process_audio_task(a, m, tid))

            elif "text" in message:
                try:
                    data = json.loads(message["text"])
                    msg_type = data.get("type")
                    if msg_type == 'voice_settings':
                        manual_voice = data.get('manual') is True
                        if 'pause_mode' in data:
                            pause_mode = data.get('pause_mode') or 'normal'
                        if 'allow_barge_in' in data:
                            allow_barge_in = bool(data.get('allow_barge_in'))
                        if 'ai_playing' in data:
                            client_ai_playing = bool(data.get('ai_playing'))
                        if data.get('stream_vad') is True:
                            stream_mode = True
                            if stream_vad is None:
                                stream_vad = StreamingSileroVAD(
                                    pause_mode=pause_mode,
                                    manual=manual_voice,
                                    allow_barge_in=allow_barge_in and not manual_voice,
                                )
                        elif data.get('stream_vad') is False:
                            stream_mode = False
                        sync_vad_state()
                    elif msg_type == 'playback_state':
                        client_ai_playing = bool(data.get('playing', False))
                        sync_vad_state()
                    elif msg_type == 'activity_start':
                        if current_task and not current_task.done():
                            await cancel_active_turn("barge_in")
                        if stream_vad is not None:
                            ev = stream_vad.start_manual_activity()
                            await websocket.send_json({
                                "type": "vad_state",
                                "state": "speech_start",
                                "barge_in": ev["barge_in"],
                                "turn_id": current_turn_id,
                            })
                    elif msg_type in ('commit_turn', 'activity_end'):
                        cancel_spec_task()
                        if stream_vad is not None:
                            ev = await asyncio.to_thread(stream_vad.force_commit)
                            if ev:
                                await websocket.send_json({
                                    "type": "vad_state",
                                    "state": "speech_end",
                                    "reason": "manual",
                                    "turn_id": current_turn_id,
                                })
                                if current_task and not current_task.done():
                                    await cancel_active_turn("superseded")
                                clip = ev["audio"]
                                spawn_turn(lambda tid, a=clip: process_audio_task(a, True, tid))
                            elif current_task is None or current_task.done():
                                await websocket.send_json({'type': 'speech_rejected', 'text': '', 'turn_id': current_turn_id})
                    elif msg_type == "interrupt":
                        print("[Barge-in] Explicit interrupt signal received.")
                        client_ai_playing = False
                        await cancel_active_turn("explicit")
                    elif msg_type == "deepdive_context":
                        topic_id = str(data.get("topic_id") or "").strip()
                        topic_title = str(data.get("topic_title") or "").strip()
                        chapter_title = str(data.get("chapter_title") or "").strip()
                        chapter_summary = str(data.get("chapter_summary") or "").strip()
                        if not topic_id and not topic_title:
                            exhibit_context = None
                        else:
                            exhibit_context = {
                                "topic_id": topic_id,
                                "topic_title": topic_title,
                                "chapter_title": chapter_title,
                                "chapter_summary": chapter_summary,
                            }
                        setter = getattr(llm, "set_exhibit_context", None)
                        if callable(setter):
                            setter(exhibit_context)
                    elif msg_type == "set_emotion":
                        if "emotion" in data:
                            emotion_override = normalize_emotion_id(data.get("emotion"))
                            emo_setter = getattr(llm, "set_emotion_override", None)
                            if callable(emo_setter):
                                emo_setter(emotion_override)
                        if "engine" in data and hasattr(tts, "set_engine"):
                            tts.set_engine(data.get("engine"))
                        active_prof = classify_docent_emotion("", "", explicit_emotion=emotion_override or "warm_guide")
                        await websocket.send_json({
                            "type": "docent_emotion",
                            "emotion": active_prof,
                            "override": emotion_override or "auto",
                            "engine": getattr(tts, "active_engine", "soprano"),
                        })
                    elif msg_type == "set_persona":
                        raw_char = data.get("character") if "character" in data else None
                        raw_name = data.get("explorer_name") if "explorer_name" in data else None
                        char_id = normalize_character_id(raw_char) if raw_char is not None else getattr(tts, "active_character", "astrosage")
                        if raw_char is not None and hasattr(tts, "set_character"):
                            tts.set_character(char_id)
                        if hasattr(llm, "set_persona"):
                            llm.set_persona(character_id=char_id if raw_char is not None else None, explorer_name=raw_name)
                        tts_model = getattr(tts, "model", None)
                        tts_ready = tts_model is not None and not type(tts_model).__module__.startswith("unittest.mock")
                        if raw_char is not None and hasattr(tts, "prewarm_character") and tts_ready:
                            async def _safe_prewarm(cid_arg=char_id):
                                try:
                                    if cid_arg not in ("astrosage", "astrosage_classic"):
                                        await tts.prewarm_character(cid_arg)
                                except Exception:
                                    pass
                                try:
                                    if hasattr(llm, "warmup"):
                                        await llm.warmup(cid_arg)
                                except Exception:
                                    pass
                            asyncio.create_task(_safe_prewarm())
                        char_spec = get_voice_character(char_id)
                        await websocket.send_json({
                            "type": "persona_state",
                            "character": {
                                "id": char_spec["id"],
                                "name": char_spec["name"],
                                "subtitle": char_spec["subtitle"],
                                "inspiration": char_spec["inspiration"],
                                "engine": char_spec["engine"],
                            },
                            "explorer_name": getattr(llm, "explorer_name", ""),
                            "engine": getattr(tts, "active_engine", "soprano"),
                        })
                    elif msg_type == "audition_emotion":
                        if "engine" in data and hasattr(tts, "set_engine"):
                            tts.set_engine(data.get("engine"))
                        target_id = normalize_emotion_id(data.get("emotion") or emotion_override or "happy") or "happy"
                        sample_prof = classify_docent_emotion("", "", explicit_emotion=target_id)
                        sample_text = str(data.get("text") or sample_prof.get("sample_text") or "Look right into the heart of the cosmos!").strip()
                        if current_task and not current_task.done():
                            await cancel_active_turn("superseded")

                        async def _audition_turn(tid, prof=sample_prof, txt=sample_text):
                            try:
                                await websocket.send_json({"type": "transcript_start", "turn_id": tid})
                                await websocket.send_json({
                                    "type": "docent_emotion",
                                    "emotion": prof,
                                    "override": emotion_override or "auto",
                                    "engine": getattr(tts, "active_engine", "kokoro"),
                                    "audition": True,
                                    "turn_id": tid,
                                })
                                await websocket.send_json({"type": "transcript_chunk", "text": txt, "turn_id": tid})
                                await websocket.send_json({"type": "transcript_end", "turn_id": tid})
                                try:
                                    audio_res = tts.generate_audio(txt, emotion=prof["id"])
                                except TypeError:
                                    audio_res = tts.generate_audio(txt)
                                audio_bytes = await audio_res if inspect.isawaitable(audio_res) else audio_res
                                if tid == current_turn_id and audio_bytes:
                                    await websocket.send_bytes(audio_bytes)
                                if tid == current_turn_id:
                                    await websocket.send_json({"type": "audio_done", "audition": True, "turn_id": tid})
                            except asyncio.CancelledError:
                                raise
                            except Exception as exc:
                                if tid == current_turn_id:
                                    await websocket.send_json({"type": "error", "message": f"Voice sample unavailable: {exc}", "turn_id": tid})
                                    await websocket.send_json({"type": "transcript_end", "turn_id": tid})
                                    await websocket.send_json({"type": "audio_done", "audition": True, "turn_id": tid})

                        spawn_turn(_audition_turn)
                    elif msg_type in ("user_text", "text_query", "visual_inspect"):
                        user_query = str(data.get("text") or "").strip()
                        req_region_id = data.get("region_id")
                        click_xy = data.get("click_xy")
                        if click_xy is None and data.get("x") is not None and data.get("y") is not None:
                            click_xy = [data.get("x"), data.get("y")]
                        if not user_query and (req_region_id or click_xy is not None):
                            user_query = "Point out and explain what we are looking at right here in the image."
                        if user_query:
                            print(f"[Text Query] User: {user_query}")
                            if current_task and not current_task.done():
                                await cancel_active_turn("superseded")
                            async def _text_turn(tid, q=user_query, reg=req_region_id, xy=click_xy):
                                await websocket.send_json({"type": "transcript", "role": "user", "text": q, "turn_id": tid})
                                await execute_query_flow(q, tid, requested_region_id=reg, click_xy=xy)
                            spawn_turn(_text_turn)
                except Exception as e:
                    print(f"[Command Error]: {e}")

    except WebSocketDisconnect:
        print("[WebSocket] Client disconnected.")
    except Exception as e:
        print(f"[WebSocket Error]: {e}")

    finally:
        cancel_spec_task()
        cancel_visual_task()
        if current_task and not current_task.done():
            current_task.cancel()
            await asyncio.gather(current_task, return_exceptions=True)
        close_fn = getattr(llm, "close", None)
        if callable(close_fn):
            await close_fn()

@app.websocket("/ws/trivia")
async def trivia_websocket(websocket: WebSocket):
    mode = websocket.query_params.get("mode", "everything")
    session = TriviaSession(
        websocket, trivia_bank, tts, recognize_audio, stt_executor, harvester,
        websocket.query_params.get("session", ""),
        mode=mode
    )
    try:
        await session.run()
    except WebSocketDisconnect:
        pass

@app.get("/api/trivia/leaderboard")
async def get_trivia_leaderboard(limit: int = 15, mode: str = None):
    entries = trivia_bank.get_leaderboard(limit=limit, mode=mode)
    return {"leaderboard": entries}

@app.post("/api/trivia/leaderboard")
async def record_trivia_leaderboard(entry: dict):
    player_name = entry.get("player_name", "Explorer")
    score = int(entry.get("score", 0))
    total = int(entry.get("total", entry.get("total_questions", 6)))
    points = int(entry.get("points", 0))
    best_streak = int(entry.get("best_streak", 0))
    difficulty = entry.get("difficulty", "medium")
    mode = entry.get("mode", "everything")
    accuracy = int(entry.get("accuracy", round((score / total) * 100) if total > 0 else 0))
    astro_title = entry.get("astro_title") or f"Cosmic Voyager [{player_name}]"

    saved = trivia_bank.record_leaderboard_entry(
        player_name=player_name,
        astro_title=astro_title,
        score=score,
        total=total,
        points=points,
        accuracy=accuracy,
        best_streak=best_streak,
        difficulty=difficulty,
        mode=mode
    )
    return {"status": "ok", "entry": saved.get("entry", saved), "rank": saved.get("rank", 1)}

@app.get("/api/cu-astrophysics/status")
async def cu_astrophysics_status():
    stats = harvester.get_cu_learning_stats()
    return {
        "status": "active",
        "domain": "University of Colorado Boulder - Department of Astrophysical and Planetary Sciences & Fiske Planetarium",
        "cu_learning": stats,
        "semantic_cache_entries": len(semantic_cache.questions),
        "trivia_cu_available": len(trivia_bank.available_cu())
    }

@app.post("/api/cu-astrophysics/train")
async def cu_astrophysics_train():
    stats = await harvester.train_and_update_knowledge(semantic_cache)
    return {"status": "success", "stats": stats}

@app.get("/healthz")
async def healthz():
    return {"status": "ready", "app": "AstroSage", "voice": tts.voice}

@app.get("/api/voice/emotions")
async def get_voice_emotions():
    return {
        "emotions": list_emotion_profiles(),
        "engine": getattr(tts, "active_engine", "soprano"),
    }


@app.get("/api/voice/characters")
async def get_voice_characters():
    active_cid = getattr(tts, "active_character", "astrosage")
    return {
        "characters": list_voice_characters(),
        "active_character": active_cid,
        "engine": getattr(tts, "active_engine", "soprano"),
    }


@app.post("/api/voice/characters/{character_id}/preview")
async def preview_voice_character(character_id: str, warm_only: bool = False):
    cid = normalize_character_id(character_id)
    spec = get_voice_character(cid)
    prev_char = getattr(tts, "active_character", "astrosage")
    prev_engine = getattr(tts, "active_engine", "soprano")
    try:
        if warm_only:
            if hasattr(tts, "prewarm_character"):
                await tts.prewarm_character(cid)
            return {"status": "ok", "character": cid}
        if hasattr(tts, "set_character"):
            tts.set_character(cid)
        audio = await tts.generate_audio(spec["sample_text"], emotion="warm_guide")
        return Response(content=audio, media_type="audio/wav")
    finally:
        if not warm_only:
            if hasattr(tts, "set_character"):
                tts.set_character(prev_char)
            elif hasattr(tts, "set_engine"):
                tts.set_engine(prev_engine)

@app.get("/api/deepdive/topics")
async def list_deepdive_topics():
    return {"status": "ok", "topics": get_deep_dive_topics()}

@app.get("/api/deepdive/topics/{topic_id}")
async def get_deepdive_topic_detail(topic_id: str):
    topic = get_deep_dive_topic(topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
    return {"status": "ok", "topic": topic}

@app.post("/api/deepdive/speak")
async def deepdive_speak(request: Request):
    payload = await request.json()
    text = payload.get("text", "")
    if not text:
        topic_id = payload.get("topicId")
        chapter_id = payload.get("chapterId")
        if topic_id and chapter_id:
            topic = get_deep_dive_topic(topic_id)
            if topic:
                for ch in topic.get("chapters", []):
                    if ch["id"] == chapter_id:
                        text = ch.get("spokenText") or ch.get("title")
                        break
    if not text:
        raise HTTPException(status_code=400, detail="Missing text to synthesize")
    audio = await tts.generate_audio(text)
    return Response(content=audio, media_type="audio/wav")

class TokenIssueRequest(BaseModel):
    user_name: str
    association_id: str
    association_title: str = None

@app.post("/api/token/issue")
async def issue_token_api(req: TokenIssueRequest, request: Request):
    token = token_manager.issue_token(
        user_name=req.user_name,
        association_id=req.association_id,
        association_title=req.association_title
    )
    token_id = token["token_id"]
    base_url = str(request.base_url).rstrip("/")
    download_url = f"{base_url}/api/token/{token_id}/pdf"
    qr_url = f"{base_url}/api/token/{token_id}/qr"
    
    return {
        "status": "issued",
        "token_id": token_id,
        "user_name": token["user_name"],
        "association_id": token["association_id"],
        "association_title": token["association_title"],
        "created_at": token["created_at"],
        "download_url": download_url,
        "qr_url": qr_url,
        "details": token.get("details", {})
    }

@app.get("/api/token/{token_id}/pdf")
async def download_token_pdf_api(token_id: str, request: Request):
    token = token_manager.get_token(token_id)
    if not token:
        raise HTTPException(status_code=404, detail="Digital token not found")
    
    base_url = str(request.base_url).rstrip("/")
    download_url = f"{base_url}/api/token/{token_id}/pdf"
    pdf_bytes = token_manager.generate_token_pdf(token, download_url=download_url)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="AstroSage-Token-{token_id}.pdf"'
        }
    )

@app.get("/api/token/{token_id}/qr")
async def get_token_qr_api(token_id: str, request: Request):
    token = token_manager.get_token(token_id)
    if not token:
        raise HTTPException(status_code=404, detail="Digital token not found")
    
    # Provide mobile-reachable LAN IP for camera scan
    lan_ip = token_manager.get_lan_ip()
    port = request.url.port or 8000
    mobile_download_url = f"http://{lan_ip}:{port}/api/token/{token_id}/pdf"
    
    qr_bytes = token_manager.generate_token_qr(token_id, download_url=mobile_download_url)
    return Response(content=qr_bytes, media_type="image/png")

class TokenDispatchRequest(BaseModel):
    user_name: str
    association_id: str
    association_title: str = None
    email: str = None

@app.post("/api/token/dispatch")
async def dispatch_token_api(req: TokenDispatchRequest):
    result = token_manager.dispatch_token_email(
        user_name=req.user_name,
        association_id=req.association_id,
        association_title=req.association_title,
        recipient_email=req.email or ""
    )
    return result

@app.get("/api/token/{token_id}")
async def get_token_api(token_id: str):
    token = token_manager.get_token(token_id)
    if not token:
        raise HTTPException(status_code=404, detail="Digital token not found")
    return token

class TokenProclaimRequest(BaseModel):
    user_name: str
    association_id: str

@app.post("/api/token/proclaim")
async def proclaim_token_api(req: TokenProclaimRequest):
    assoc = token_manager.get_association(req.association_id)
    title = assoc["title"] if assoc else req.association_id.title()
    motto = assoc["motto"] if assoc else "Per Aspera Ad Astra"
    text = (
        f"Attention observatory and cosmos. Explorer {req.user_name} has officially aligned with the stars. "
        f"By authority of Fiske Planetarium and CU Boulder Astrophysics, you are formally inducted into {title}. "
        f"Remember your order's creed: {motto}. Journey ever forward."
    )
    audio = await tts.generate_audio(text)
    return Response(content=audio, media_type="audio/wav")

ALLOWED_VISUAL_PROXY_HOSTS = frozenset({
    "images-assets.nasa.gov",
    "upload.wikimedia.org",
    "thumb.wikimedia.org",
    "www.isro.gov.in",
})
VISUAL_PROXY_USER_AGENT = "AstroSage/1.0 (https://colorado.edu/fiske; astronomy education)"
VISUAL_PROXY_MAX_BYTES = 8 * 1024 * 1024
VISUAL_PROXY_CACHE_LIMIT = 64
_VISUAL_PROXY_CACHE: OrderedDict[str, tuple[str, bytes]] = OrderedDict()
_VISUAL_PROXY_CACHE_LOCK = Lock()


def _validate_visual_proxy_url(url: str) -> str:
    parsed = urllib.parse.urlparse((url or "").strip())
    hostname = (parsed.hostname or "").lower()
    if (
        parsed.scheme.lower() != "https"
        or hostname not in ALLOWED_VISUAL_PROXY_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 443)
    ):
        raise HTTPException(status_code=400, detail="Unsupported visual host")
    return parsed.geturl()


def _fetch_visual_proxy_sync(url: str) -> tuple[str, bytes]:
    cache_key = hashlib.sha256(url.encode("utf-8")).hexdigest()
    with _VISUAL_PROXY_CACHE_LOCK:
        cached = _VISUAL_PROXY_CACHE.get(cache_key)
        if cached is not None:
            _VISUAL_PROXY_CACHE.move_to_end(cache_key)
            return cached

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": VISUAL_PROXY_USER_AGENT,
            "Accept": "image/*,*/*;q=0.8",
        },
    )
    ssl_ctx = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(req, context=ssl_ctx, timeout=10) as resp:
        final_url = getattr(resp, "geturl", lambda: url)() or url
        _validate_visual_proxy_url(final_url)
        headers = getattr(resp, "headers", None)
        raw_ct = (headers.get("Content-Type", "") if headers is not None else "") or ""
        content_type = raw_ct.split(";", 1)[0].strip().lower()
        if not content_type.startswith("image/"):
            raise ValueError(f"Non-image content type: {content_type!r}")
        content_len_hdr = headers.get("Content-Length") if headers is not None else None
        if content_len_hdr is not None:
            try:
                if int(content_len_hdr) > VISUAL_PROXY_MAX_BYTES:
                    raise ValueError("Image exceeds maximum allowed size")
            except ValueError as exc:
                if "exceeds" in str(exc):
                    raise
        raw = resp.read(VISUAL_PROXY_MAX_BYTES + 1)
        if not raw or len(raw) > VISUAL_PROXY_MAX_BYTES:
            raise ValueError("Image empty or exceeds 8MB limit")

    with _VISUAL_PROXY_CACHE_LOCK:
        _VISUAL_PROXY_CACHE[cache_key] = (content_type, raw)
        _VISUAL_PROXY_CACHE.move_to_end(cache_key)
        while len(_VISUAL_PROXY_CACHE) > VISUAL_PROXY_CACHE_LIMIT:
            _VISUAL_PROXY_CACHE.popitem(last=False)
    return content_type, raw


@app.get("/api/visual/proxy")
async def proxy_visual_image(url: str):
    validated_url = _validate_visual_proxy_url(url)
    try:
        content_type, raw = await asyncio.to_thread(_fetch_visual_proxy_sync, validated_url)
    except HTTPException:
        raise
    except Exception as exc:
        logging.getLogger("uvicorn.error").warning("Visual proxy fetch failed for %s: %s", validated_url, exc)
        raise HTTPException(status_code=502, detail="Upstream visual unavailable")
    return Response(
        content=raw,
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=86400"},
    )


# Mount and Serve Unified Production Frontend (Single Web App)
frontend_dist = os.getenv("ASTROSAGE_FRONTEND_DIR", os.path.abspath(os.path.join(os.path.dirname(__file__), "../frontend/dist")))
if os.path.exists(frontend_dist):
    assets_dir = os.path.join(frontend_dist, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"])
    async def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="API route not found")
        file_path = os.path.join(frontend_dist, full_path)
        if full_path and os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        public_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../frontend/public"))
        pub_path = os.path.join(public_dir, full_path)
        if full_path and os.path.exists(pub_path) and os.path.isfile(pub_path):
            return FileResponse(pub_path)
        return FileResponse(os.path.join(frontend_dist, "index.html"))
