import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

def trabajo(n):
    return sum(i * i for i in range(n))

if __name__ == "__main__":
    for Ejecutor in (ThreadPoolExecutor, ProcessPoolExecutor):
        t0 = time.perf_counter()
        with Ejecutor(max_workers=4) as ex:
            resultados = list(ex.map(trabajo, [5_000_000] * 8))
        print(f"{Ejecutor.__name__:20} {time.perf_counter() - t0:.2f} s")
