import time

def calcular():                    # CPU-bound
    return sum(i * i for i in range(10_000_000))

def esperar():                     # I/O-bound: simula la red
    time.sleep(1)

for tarea in (calcular, esperar):
    t0, c0 = time.perf_counter(), time.process_time()
    tarea()
    reloj = time.perf_counter() - t0
    cpu = time.process_time() - c0
    print(f"{tarea.__name__:9} reloj {reloj:.2f} s · CPU {cpu:.2f} s")
