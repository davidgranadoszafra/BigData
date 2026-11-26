import threading
import time

saldo = 0
cerrojo = threading.Lock()

def ingresar():
    global saldo
    for _ in range(1000):
        with cerrojo:          # solo un hilo a la vez aquí dentro
            actual = saldo
            time.sleep(0)
            saldo = actual + 1

hilos = [threading.Thread(target=ingresar) for _ in range(4)]
for h in hilos: h.start()
for h in hilos: h.join()
print("esperado 4000 · obtenido", saldo)
