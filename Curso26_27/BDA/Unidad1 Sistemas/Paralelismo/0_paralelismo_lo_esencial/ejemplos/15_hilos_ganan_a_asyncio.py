import asyncio
import hashlib
import os
import time
from concurrent.futures import ThreadPoolExecutor

datos = [os.urandom(200_000_000) for _ in range(4)]  # 4 bloques de 200 MB

def resumen(b):
    return hashlib.sha256(b).hexdigest()   # C: suelta el GIL

async def resumen_async(b):
    return resumen(b)                      # no hay nada que esperar

async def con_asyncio():
    return await asyncio.gather(*(resumen_async(b) for b in datos))

t0 = time.perf_counter(); [resumen(b) for b in datos]
print(f"uno a uno  {time.perf_counter() - t0:.2f} s")
t0 = time.perf_counter(); asyncio.run(con_asyncio())
print(f"asyncio    {time.perf_counter() - t0:.2f} s")
t0 = time.perf_counter()
with ThreadPoolExecutor(4) as ex:
    list(ex.map(resumen, datos))
print(f"4 hilos    {time.perf_counter() - t0:.2f} s")
