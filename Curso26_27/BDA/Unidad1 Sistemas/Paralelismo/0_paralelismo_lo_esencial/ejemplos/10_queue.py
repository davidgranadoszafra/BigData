from multiprocessing import Process, Queue

def trabajador(n, cola):
    cola.put((n, n * n))          # mete el resultado en la cola

if __name__ == "__main__":
    cola = Queue()
    procesos = [Process(target=trabajador, args=(n, cola)) for n in range(4)]
    for p in procesos:
        p.start()
    resultados = [cola.get() for _ in procesos]   # recoge 4 mensajes
    for p in procesos:
        p.join()
    print(sorted(resultados))
