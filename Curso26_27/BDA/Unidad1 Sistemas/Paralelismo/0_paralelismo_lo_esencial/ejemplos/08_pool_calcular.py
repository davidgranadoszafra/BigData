import time
from multiprocessing import Pool

def trabajo(n):
    return sum(i * i for i in range(n))

if __name__ == "__main__":
    tareas = [5_000_000] * 8

    t0 = time.perf_counter()
    r1 = [trabajo(n) for n in tareas]
    print(f"secuencial  {time.perf_counter() - t0:.2f} s")

    t0 = time.perf_counter()
    with Pool(processes=4) as pool:
        r2 = pool.map(trabajo, tareas)     # reparte la lista
    print(f"Pool(4)     {time.perf_counter() - t0:.2f} s")
    print("mismo resultado:", r1 == r2)
