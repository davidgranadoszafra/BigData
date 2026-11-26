import asyncio
import time

async def mal(i):
    time.sleep(1)               # ¡bloquea a todos!

async def bien(i):
    await asyncio.sleep(1)      # cede el turno

async def medir(f):
    t0 = time.perf_counter()
    await asyncio.gather(*(f(i) for i in range(5)))
    print(f"{f.__name__:4} {time.perf_counter() - t0:.2f} s")

asyncio.run(medir(mal))
asyncio.run(medir(bien))
