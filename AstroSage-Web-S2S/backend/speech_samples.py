"""Explicit, local-only enrollment samples. Normal conversations are never saved."""
import base64
import io
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
import numpy as np
import soundfile as sf
from fastapi import APIRouter, Request, HTTPException

router = APIRouter()

def sample_root():
    return Path(os.getenv('ASTROSAGE_DATA_DIR', Path(__file__).parent / 'cache')) / 'speech-samples'

def save_sample(payload, root=None):
    if payload.get('consent') is not True:
        raise ValueError('Recording consent is required.')
    transcript = str(payload.get('transcript', '')).strip()
    session = str(payload.get('session', ''))
    if not transcript or len(transcript) > 4000 or not re.fullmatch(r'[a-zA-Z0-9-]{8,64}', session):
        raise ValueError('An accurate transcript and session identifier are required.')
    data = base64.b64decode(payload.get('audio', ''), validate=True)
    if len(data) % 4 or not 3200 * 4 <= len(data) <= 60 * 16000 * 4:
        raise ValueError('Record between 0.2 and 60 seconds of speech.')
    audio = np.frombuffer(data, dtype='<f4')
    if not np.isfinite(audio).all() or np.max(np.abs(audio)) > 1.01:
        raise ValueError('Invalid audio samples.')
    identifier = str(uuid.uuid4())
    folder = (Path(root) if root else sample_root()) / identifier
    folder.mkdir(parents=True, mode=0o700)
    try:
        sf.write(folder / 'audio.wav', audio, 16000, subtype='PCM_16')
        (folder / 'metadata.json').write_text(json.dumps({
            'id': identifier, 'transcript': transcript, 'session': session,
            'consent': True, 'created': datetime.now(timezone.utc).isoformat(),
            'purpose': 'Local speech personalization and evaluation',
        }, indent=2))
    except Exception:
        for file in folder.iterdir(): file.unlink()
        folder.rmdir()
        raise
    return identifier

@router.post('/speech/samples')
async def collect_sample(request: Request):
    origin = request.headers.get('origin', '')
    allowed = {str(request.base_url).rstrip('/'), 'http://localhost:5173', 'http://127.0.0.1:5173'}
    if origin not in allowed or request.headers.get('x-astrosage-local') != '1':
        raise HTTPException(403, 'Use Speech setup in AstroSage.')
    body = bytearray()
    async for part in request.stream():
        body.extend(part)
        if len(body) > 5_300_000:
            raise HTTPException(413, 'Recording is too large.')
    try:
        payload = json.loads(body)
        if not isinstance(payload, dict): raise ValueError('Invalid sample.')
        identifier = save_sample(payload)
    except (ValueError, TypeError) as exc:
        raise HTTPException(400, str(exc)) from exc
    return {'id': identifier, 'saved': True, 'location': str(sample_root())}
