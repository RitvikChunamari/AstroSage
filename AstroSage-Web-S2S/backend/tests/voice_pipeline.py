"""Live integration test: run the backend first; uses real models, no mocks.
Usage: venv/bin/python tests/voice_pipeline.py /tmp/astrosage-qwen-input.wav
"""
import asyncio
import os
import io
import json
import sys
import time
import wave
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from websockets.asyncio.client import connect

async def main():
    if len(sys.argv) > 1:
        fixture = sys.argv[1]
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from tts import ProfessionalTTS
        engine = ProfessionalTTS()
        try:
            fixture = io.BytesIO(await engine.generate_audio('Why do stars shine?'))
        finally:
            engine.close()
    samples, sr = sf.read(fixture, dtype='float32')
    samples = resample_poly(samples, 16000, sr).astype('<f4')
    events, audio, reply = [], [], []
    started = time.monotonic()
    async with connect(os.getenv('ASTROSAGE_TEST_WS', 'ws://127.0.0.1:8000/ws'), max_size=16*1024*1024) as ws:
        await ws.send(samples.tobytes())
        async with asyncio.timeout(240):
            async for message in ws:
                if isinstance(message, bytes):
                    with wave.open(io.BytesIO(message)) as w:
                        assert w.getframerate() == 24000 and w.getnchannels() == 1
                        data = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2')
                        assert data.size and np.max(np.abs(data.astype(float))) > 100
                    audio.append(message)
                else:
                    event = json.loads(message)
                    events.append(event)
                    print(event, flush=True)
                    assert event['type'] != 'error', event
                    if event['type'] == 'transcript_chunk': reply.append(event['text'])
                    if event['type'] == 'audio_done': break
        assert any(e['type'] == 'transcript' and 'stars' in e['text'].lower() for e in events)
        assert any(e['type'] == 'transcript_end' for e in events)
        assert audio and reply
        assert not any(s in ''.join(reply) for s in ['communication error', 'signal disrupted'])
        Path('/tmp/astrosage-professional-response.wav').write_bytes(audio[0])
        # Check immediate interruption and continued socket usability.
        await ws.send(json.dumps({'type':'user_text','text':'Explain neutron stars'}))
        await ws.send(json.dumps({'type':'interrupt'}))
        async with asyncio.timeout(20):
            while True:
                event = await ws.recv()
                if isinstance(event, str) and json.loads(event)['type'] == 'interrupted': break
        print(json.dumps({'result':'PASS','audio_chunks':len(audio),'seconds':round(time.monotonic()-started,2),'interruption':'PASS'}))

asyncio.run(main())
