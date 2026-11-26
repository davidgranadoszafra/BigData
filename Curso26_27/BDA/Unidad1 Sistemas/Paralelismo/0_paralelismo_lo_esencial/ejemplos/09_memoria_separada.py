from multiprocessing import Process

lista = []

def anadir():
    lista.append("hola")
    print("dentro del hijo:", lista)

if __name__ == "__main__":
    p = Process(target=anadir)
    p.start()
    p.join()
    print("en el padre:    ", lista)
