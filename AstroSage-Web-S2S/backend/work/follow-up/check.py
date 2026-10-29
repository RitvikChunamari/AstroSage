import asyncio,json,time,io,wave,sys
from websockets.asyncio.client import connect
async def main():
 async with connect(sys.argv[1].replace('http:','ws:')+'/ws') as ws:
  await ws.send(json.dumps({'type':'user_text','text':'Tell me about Chandrayaan 3'}))
  text=''; audio=0;start=time.perf_counter()
  async with asyncio.timeout(90):
   async for msg in ws:
    if isinstance(msg,bytes):
     with wave.open(io.BytesIO(msg)) as w: assert w.getnframes()>0
     audio+=1
    else:
     e=json.loads(msg)
     assert e['type']!='error',e
     if e['type']=='transcript_chunk': text+=e['text']
     if e['type']=='audio_done':break
  assert text.endswith('?') and text.count('?')==1,text
  assert audio
  print(json.dumps({'seconds':round(time.perf_counter()-start,2),'audio_chunks':audio,'reply':text}),flush=True)
asyncio.run(main())
