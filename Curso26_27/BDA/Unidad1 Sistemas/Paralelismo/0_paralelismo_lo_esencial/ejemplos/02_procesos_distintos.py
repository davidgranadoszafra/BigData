import html
import os
from multiprocessing import Process

def quien_soy():
    print(f"proceso {os.getpid()}")

if __name__ == "__main__":                    # ¡obligatorio con procesos!
    quien_soy()
    procesos = [Process(target=quien_soy) for _ in range(3)]
    for p in procesos:
        p.start()
    for p in procesos:
        p.join()
