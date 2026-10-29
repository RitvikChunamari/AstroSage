import os
import io
import re
import json
import asyncio
import numpy as np
import random
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from stt import transcribe_audio
from llm import AstroSageLLM
from tts import Qwen3TTS
from visuals.library import resolve_space_visual
from services.semantic_cache import SemanticCosmologyCache
from services.harvester import DailyKnowledgeHarvester
from services.model_updater import AstroSageModelUpdater

app = FastAPI(title="AstroSage S2S Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize engines
llm = AstroSageLLM()
tts = Qwen3TTS()
semantic_cache = SemanticCosmologyCache()
harvester = DailyKnowledgeHarvester()
model_updater = AstroSageModelUpdater()

@app.on_event("startup")
async def startup_event():
    await tts.initialize()
    asyncio.create_task(harvester.harvest_all())
    asyncio.create_task(model_updater.check_for_updates())

@app.on_event("shutdown")
async def shutdown_event():
    tts.close()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("[WebSocket] Client connected to AstroSage S2S.")
    
    current_task = None

    async def execute_query_flow(text: str):
        try:
            await _execute_query_flow(text)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f"[Voice Pipeline Error]: {exc}")
            await websocket.send_json({"type": "error", "message": "Speech generation failed. Please try again."})
            await websocket.send_json({"type": "transcript_end"})

    async def _execute_query_flow(text: str):
        # 1. Dysarthric Alignment & Cosmic Entity Recognition
        from stt import correct_dysarthric_transcript
        cleaned_text = correct_dysarthric_transcript(text)
        if cleaned_text != text:
            print(f"[Query Normalized] '{text}' -> '{cleaned_text}'")
            text = cleaned_text

        # 2. Hero Visual Telemetry Resolver (Instant match from Curated Catalog or NASA/Wiki APIs)
        loop = asyncio.get_running_loop()
        visual = None
        try:
            visual = await loop.run_in_executor(None, resolve_space_visual, text)
            if visual:
                print(f"[Visual Telemetry] Pulled from {visual.get('agency', 'NASA')}: {visual.get('title')}")
                await websocket.send_json({"type": "media_hud", "visual": visual})
        except Exception as e:
            print(f"[Visual Fetch Notice]: {e}")

        # 3. Sub-10ms Semantic Vector Cache Check
        cached_result = semantic_cache.query(text, threshold=0.82)
        if cached_result:
            cached_answer, visual_id, score = cached_result
            print(f"[Semantic Cache HIT] (score: {score:.2f}) -> {cached_answer[:60]}...")
            
            # Clean any leading Ah
            clean_cached = re.sub(r"^\s*(ah|oh|well|alas|hmm)[,\s!.-]+", "", cached_answer, flags=re.IGNORECASE)

            await websocket.send_json({"type": "transcript_start", "role": "assistant"})
            await websocket.send_json({"type": "transcript_chunk", "text": clean_cached})
            
            # Synthesize cached answer with sentence splitting for natural prosody
            sentences = re.split(r'([.?!]+(?:\s+|\n+|$))', clean_cached)
            for i in range(0, len(sentences) - 1, 2):
                sent_text = (sentences[i] + sentences[i+1]).strip()
                sent_text = re.sub(r"^\s*(ah|oh|well|alas|hmm)[,\s!.-]+", "", sent_text, flags=re.IGNORECASE)
                if len(sent_text) > 1:
                    wav_bytes = await tts.generate_audio(sent_text)
                    if wav_bytes:
                        await websocket.send_bytes(wav_bytes)

            await websocket.send_json({"type": "transcript_end"})
            await websocket.send_json({"type": "audio_done"})
            return

        # 4. Check Daily Harvested Ingestion Context for RAG
        rag_context = harvester.get_recent_context(text)

        # 5. LLM Streaming & Sentence-Level TTS Synthesis
        full_text = ""
        sentence_buffer = ""
        is_first_chunk = True

        try:
            await websocket.send_json({"type": "transcript_start", "role": "assistant"})
            
            async for chunk in llm.generate_response_stream(text, rag_context=rag_context):
                clean_chunk = re.sub(r"<\|.*?\|>", "", chunk)
                clean_chunk = re.sub(r"[*#`_~]", "", clean_chunk)
                
                if is_first_chunk and clean_chunk:
                    clean_chunk = re.sub(r"^\s*(ah|oh|well|alas|hmm)[,\s!.-]*", "", clean_chunk, flags=re.IGNORECASE)
                    if clean_chunk.strip():
                        is_first_chunk = False
                
                if clean_chunk:
                    full_text += clean_chunk
                    sentence_buffer += clean_chunk
                    await websocket.send_json({"type": "transcript_chunk", "text": clean_chunk})
                    
                    # Sentence boundary regex detection
                    while True:
                        match = re.search(r'([.?!])(\s+|\n+)', sentence_buffer)
                        if not match:
                            break
                            
                        split_idx = match.end()
                        sentence_to_speak = sentence_buffer[:split_idx].strip()
                        sentence_to_speak = re.sub(r"^\s*(ah|oh|well|alas|hmm)[,\s!.-]+", "", sentence_to_speak, flags=re.IGNORECASE)
                        
                        if len(sentence_to_speak) > 1:
                            wav_bytes = await tts.generate_audio(sentence_to_speak)
                            if wav_bytes:
                                await websocket.send_bytes(wav_bytes)
                                
                        sentence_buffer = sentence_buffer[split_idx:]

            # Flush remaining buffer
            if sentence_buffer.strip():
                clean_tail = re.sub(r"^\s*(ah|oh|well|alas|hmm)[,\s!.-]+", "", sentence_buffer.strip(), flags=re.IGNORECASE)
                if len(clean_tail) > 1:
                    wav_bytes = await tts.generate_audio(clean_tail)
                    if wav_bytes:
                        await websocket.send_bytes(wav_bytes)

            print(f"[AstroSage] {full_text}")

            # Auto-learn: dynamically cache query-answer pair
            if len(full_text) > 20:
                semantic_cache.add_entry(text, full_text, visual["id"] if visual else None)

            await websocket.send_json({"type": "transcript_end"})
            await websocket.send_json({"type": "audio_done"})
            
        except asyncio.CancelledError:
            print(f"[AstroSage Interrupted] Halting generation immediately.")
            await websocket.send_json({"type": "interrupted"})
            await websocket.send_json({"type": "transcript_end"})
            raise
        except Exception as e:
            print(f"[LLM/TTS Error]: {e}")
            await websocket.send_json({"type": "error", "message": "Failed processing request."})

    async def process_audio_task(audio_data: np.ndarray):
        try:
            text = transcribe_audio(audio_data)
            print(f"[STT] User: {text}")
            if not text or len(text) < 2 or "[" in text or "]" in text:
                return
            await websocket.send_json({"type": "transcript", "role": "user", "text": text})
            await execute_query_flow(text)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"[STT Error]: {e}")
            await websocket.send_json({"type": "error", "message": "Voice transcription failed."})

    try:
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break
            if "bytes" in message:
                audio_bytes = message["bytes"]
                audio_data = np.frombuffer(audio_bytes, dtype=np.float32)
                if len(audio_data) == 0:
                    continue
                
                # Barge-in: Cancel active response immediately
                if current_task and not current_task.done():
                    print("[Barge-in] Cancelling active generation on incoming audio...")
                    current_task.cancel()
                    
                current_task = asyncio.create_task(process_audio_task(audio_data))
                
            elif "text" in message:
                try:
                    data = json.loads(message["text"])
                    msg_type = data.get("type")
                    if msg_type == "interrupt":
                        print("[Barge-in] Explicit interrupt signal received.")
                        if current_task and not current_task.done():
                            current_task.cancel()
                        await websocket.send_json({"type": "interrupted"})
                    elif msg_type == "user_text":
                        user_query = data.get("text", "").strip()
                        if user_query:
                            print(f"[Text Query] User: {user_query}")
                            if current_task and not current_task.done():
                                current_task.cancel()
                            await websocket.send_json({"type": "transcript", "role": "user", "text": user_query})
                            current_task = asyncio.create_task(execute_query_flow(user_query))
                except Exception as e:
                    print(f"[Command Error]: {e}")

    except WebSocketDisconnect:
        print("[WebSocket] Client disconnected.")
    except Exception as e:
        print(f"[WebSocket Error]: {e}")

    finally:
        if current_task and not current_task.done():
            current_task.cancel()
            await asyncio.gather(current_task, return_exceptions=True)

# Mount and Serve Unified Production Frontend (Single Web App)
frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), "../frontend/dist"))
if os.path.exists(frontend_dist):
    assets_dir = os.path.join(frontend_dist, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"])
    async def serve_spa(full_path: str):
        file_path = os.path.join(frontend_dist, full_path)
        if full_path and os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(frontend_dist, "index.html"))
