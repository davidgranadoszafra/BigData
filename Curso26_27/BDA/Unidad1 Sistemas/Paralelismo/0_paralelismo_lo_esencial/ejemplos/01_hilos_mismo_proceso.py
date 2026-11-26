import html
import os
import threading

def quien_soy():
    print(f"proceso {os.getpid()} · {threading.current_thread().name}")

quien_soy()                                   # el hilo principal
hilos = [threading.Thread(target=quien_soy) for _ in range(3)]
for h in hilos:
    h.start()                                 # arranca el hilo
for h in hilos:
    h.join()                                  # espera a que termine
