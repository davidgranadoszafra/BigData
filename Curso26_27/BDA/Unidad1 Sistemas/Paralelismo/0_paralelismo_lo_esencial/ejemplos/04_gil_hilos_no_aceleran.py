import sys
import threading
import time

def trabajo(n=5_000_000):
    total = 0
    for i in range(n):
        total += i * i

t0 = time.perf_counter()
for _ in range(4):
    trabajo()
print(f"secuencial  {time.perf_counter() - t0:.2f} s")

t0 = time.perf_counter()
hilos = [threading.Thread(target=trabajo) for _ in range(4)]
for h in hilos: h.start()
for h in hilos: h.join()
print(f"4 hilos     {time.perf_counter() - t0:.2f} s")
print("GIL activo:", sys._is_gil_enabled())
print(f"cambio de turno cada {sys.getswitchinterval() * 1000:.0f} ms")
