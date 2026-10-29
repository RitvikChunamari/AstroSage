import asyncio,json,time,io,wave,sys
from pathlib import Path
from websockets.asyncio.client import connect
async def main():
 prompt=sys.argv[2] if len(sys.argv)>2 else 'Explain in two brief sentences why stars twinkle when planets usually do not.'
 started=time.perf_counter(); first_text=first_audio=None; reply=[]; chunks=[]
 async with connect('ws://127.0.0.1:8000/ws',max_size=16000000) as ws:
  await ws.send(json.dumps({'type':'user_text','text':prompt}))
  async with asyncio.timeout(240):
   async for msg in ws:
    elapsed=time.perf_counter()-started
    if isinstance(msg,bytes):
     if first_audio is None: first_audio=elapsed
     with wave.open(io.BytesIO(msg)) as w: chunks.append(w.readframes(w.getnframes()))
    else:
     e=json.loads(msg)
     if e['type']=='error': raise RuntimeError(e)
     if e['type']=='transcript_chunk':
      if first_text is None: first_text=elapsed
      reply.append(e['text'])
     if e['type']=='audio_done': break
 result=dict(prompt=prompt,first_text=first_text,first_audio=first_audio,total=time.perf_counter()-started,reply=''.join(reply),audio_seconds=sum(map(len,chunks))/48000)
 out=Path(sys.argv[1]);out.with_suffix('.json').write_text(json.dumps(result,indent=2))
 with wave.open(str(out.with_suffix('.wav')),'wb') as w:
  w.setparams((1,2,24000,0,'NONE','not compressed'));w.writeframes(b''.join(chunks))
 print(json.dumps(result),flush=True)
asyncio.run(main())
