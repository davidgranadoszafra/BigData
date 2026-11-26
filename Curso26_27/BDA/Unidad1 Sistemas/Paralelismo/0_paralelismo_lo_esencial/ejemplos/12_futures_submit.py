import time
from concurrent.futures import ThreadPoolExecutor, as_completed

def consultar(segundos):
    time.sleep(segundos)                  # cada API tarda distinto
    return f"API que tarda {segundos} s"

t0 = time.perf_counter()
with ThreadPoolExecutor(max_workers=3) as ex:
    futuros = [ex.submit(consultar, s) for s in (3, 1, 2)]
    for f in as_completed(futuros):       # en orden de llegada
        print(f"{time.perf_counter() - t0:.1f} s ·", f.result())
