import threading
import time

saldo = 0

def ingresar():
    global saldo
    for _ in range(1000):
        actual = saldo         # 1. leo el saldo
        time.sleep(0)          #    (aquí puedo perder el turno)
        saldo = actual + 1     # 2. escribo el saldo + 1

hilos = [threading.Thread(target=ingresar) for _ in range(4)]
for h in hilos: h.start()
for h in hilos: h.join()
print("esperado 4000 · obtenido", saldo)
