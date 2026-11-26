import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

def esperar(_):
    time.sleep(1)                      # suelta el GIL mientras espera

def calcular(_):
    return sum(i * i for i in range(5_000_000))

def medir(tarea, Ejecutor=None):
    t0 = time.perf_counter()
    if Ejecutor is None:
        for x in range(4):
            tarea(x)
    else:
        with Ejecutor(max_workers=4) as ex:
            list(ex.map(tarea, range(4)))
    return time.perf_counter() - t0

if __name__ == "__main__":
    print("4 tareas     una a una  4 hilos  4 procesos")
    for tarea in (esperar, calcular):
        t = [medir(tarea), medir(tarea, ThreadPoolExecutor), medir(tarea, ProcessPoolExecutor)]
        print(f"{tarea.__name__:9} " + "".join(f"{x:9.2f} s" for x in t))
