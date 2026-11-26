import asyncio
import time

async def descargar(url):
    await asyncio.sleep(1)               # cedo el turno mientras espero
    return f"ok {url}"

async def main():
    urls = [f"web{i}.com" for i in range(1000)]
    t0 = time.perf_counter()
    resultados = await asyncio.gather(*(descargar(u) for u in urls))
    print(len(resultados), f"descargas en {time.perf_counter() - t0:.2f} s")

asyncio.run(main())                      # arranca el bucle de eventos
