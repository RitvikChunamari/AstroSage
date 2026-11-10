import os
import io
import re
import json
import asyncio
import numpy as np
import random
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Response, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from stt import recognize_audio
from llm import AstroSageLLM
from tts import ProfessionalTTS
from speech_pipeline import stream_answer
from concurrent.futures import ThreadPoolExecutor
import logging
import time
from visuals.library import resolve_space_visual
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
tts = ProfessionalTTS()
stt_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="transcription")
semantic_cache = SemanticCosmologyCache()
harvester = DailyKnowledgeHarvester()
model_updater = AstroSageModelUpdater()
trivia_bank = TriviaBank()
daily_task = None

async def daily_discoveries():
    while True:
        try:
            await harvester.harvest_all(semantic_cache)
            await trivia_bank.replenish(harvester.items)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logging.getLogger("uvicorn.error").warning("Daily discovery refresh failed: %s", exc)
        await asyncio.sleep(24 * 60 * 60)


@app.on_event("startup")
async def startup_event():
    await tts.initialize()
    try:
        await AstroSageLLM().warmup()
    except Exception as exc:
        logging.getLogger("uvicorn.error").warning("AI warmup unavailable; offline trivia remains available: %s", exc)
    global daily_task
    daily_task = asyncio.create_task(daily_discoveries())
    asyncio.create_task(model_updater.check_for_updates())

@app.on_event("shutdown")
async def shutdown_event():
    if daily_task:
        daily_task.cancel()
        await asyncio.gather(daily_task, return_exceptions=True)
    await trivia_bank.close()
    tts.close()
    stt_executor.shutdown(wait=True, cancel_futures=True)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("[WebSocket] Client connected to AstroSage S2S.")
    
    current_task = None
    llm = AstroSageLLM()
    manual_voice = False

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
        started = time.perf_counter()
        first_text = first_audio = None
        text_done = None

        async def send_event(event):
            nonlocal first_text, text_done
            if event['type'] == 'transcript_chunk' and first_text is None:
                first_text = time.perf_counter() - started
            if event['type'] == 'transcript_end':
                text_done = time.perf_counter() - started
            await websocket.send_json(event)

        async def send_audio(audio):
            nonlocal first_audio
            if first_audio is None:
                first_audio = time.perf_counter() - started
            await websocket.send_bytes(audio)

        async def update_visual():
            try:
                visual = await asyncio.wait_for(
                    asyncio.to_thread(resolve_space_visual, text), timeout=5,
                )
                if visual:
                    await websocket.send_json({'type': 'media_hud', 'visual': visual})
            except Exception as exc:
                logging.getLogger('uvicorn.error').debug('Visual lookup unavailable: %s', exc)

        # Visual I/O never gates the response. Cancel late results on interruption.
        visual_task = asyncio.create_task(update_visual())
        try:
            # Use only exact curated first-turn answers. Similarity can confuse
            # different questions; generated claims should not become verified facts.
            cached = semantic_cache.query_exact(text) if len(llm.history) == 1 else None
            if cached:
                async def chunks():
                    yield cached
                await stream_answer(chunks(), tts, send_event, send_audio)
                llm.history.extend([{'role': 'user', 'content': text},
                                    {'role': 'assistant', 'content': cached}])
            else:
                context = harvester.get_recent_context(text)
                await stream_answer(llm.generate_response_stream(text, context),
                                    tts, send_event, send_audio)
            logging.getLogger('uvicorn.error').info(
                'Response timing: text=%.2fs audio=%.2fs text_done=%.2fs complete=%.2fs',
                first_text or 0, first_audio or 0, text_done or 0, time.perf_counter() - started,
            )
        finally:
            visual_task.cancel()
            await asyncio.gather(visual_task, return_exceptions=True)

    async def process_audio_task(audio_data: np.ndarray, manual=False):
        try:
            result = await asyncio.get_running_loop().run_in_executor(stt_executor, recognize_audio, audio_data, manual)
            if not result.text or not result.text.strip():
                await websocket.send_json({'type': 'speech_rejected', 'text': ''})
                return
            text = result.text.strip()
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
                if len(audio_bytes) % 4 or len(audio_bytes) > 16000 * 60 * 4:
                    await websocket.send_json({'type': 'speech_rejected', 'text': ''})
                    continue
                audio_data = np.frombuffer(audio_bytes, dtype=np.float32)
                if len(audio_data) == 0:
                    continue
                
                # Gemini Live style barge-in: If user speaks while previous speech is in progress,
                # immediately cancel active assistant task and process the user's speech.
                if current_task and not current_task.done():
                    print("[Barge-in] User speech received during active speech; cancelling previous task.")
                    current_task.cancel()
                    await asyncio.gather(current_task, return_exceptions=True)
                    await websocket.send_json({"type": "interrupted"})
                    
                current_task = asyncio.create_task(process_audio_task(audio_data, manual_voice))
                
            elif "text" in message:
                try:
                    data = json.loads(message["text"])
                    msg_type = data.get("type")
                    if msg_type == 'voice_settings':
                        manual_voice = data.get('manual') is True
                    elif msg_type == "interrupt":
                        print("[Barge-in] Explicit interrupt signal received.")
                        if current_task and not current_task.done():
                            current_task.cancel()
                            await asyncio.gather(current_task, return_exceptions=True)
                        await websocket.send_json({"type": "interrupted"})
                    elif msg_type == "user_text":
                        user_query = data.get("text", "").strip()
                        if user_query:
                            print(f"[Text Query] User: {user_query}")
                            if current_task and not current_task.done():
                                current_task.cancel()
                                await asyncio.gather(current_task, return_exceptions=True)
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
