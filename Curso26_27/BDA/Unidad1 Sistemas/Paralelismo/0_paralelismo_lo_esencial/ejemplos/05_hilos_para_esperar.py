import threading
import time

def descargar(url):
    time.sleep(1)                       # esperando a la red

urls = [f"web{i}.com" for i in range(10)]

t0 = time.perf_counter()
for u in urls:
    descargar(u)
print(f"una tras otra: {time.perf_counter() - t0:.2f} s")

t0 = time.perf_counter()
hilos = [threading.Thread(target=descargar, args=(u,)) for u in urls]
for h in hilos: h.start()
for h in hilos: h.join()
print(f"con 10 hilos:  {time.perf_counter() - t0:.2f} s")
