import asyncio, sys
LISTEN=("172.17.0.1",11434); TARGET=("127.0.0.1",11434)
async def pipe(r,w):
    try:
        while (d:=await r.read(65536)): w.write(d); await w.drain()
    except Exception: pass
    finally: w.close()
async def handle(cr,cw):
    tr,tw=await asyncio.open_connection(*TARGET)
    await asyncio.gather(pipe(cr,tw),pipe(tr,cw))
async def main():
    s=await asyncio.start_server(handle,*LISTEN); print("listening",LISTEN,flush=True)
    async with s: await s.serve_forever()
asyncio.run(main())
