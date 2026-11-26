# Laboratorio Práctico 01: Benchmarking del GIL, Generación Masiva en Paralelo, Contenedores Docker y Stress Testing con Locust

**Módulo:** Big Data Aplicado (5075)  
**Ciclo:** Curso de Especialización en Inteligencia Artificial y Big Data (IES San Vicente)  
**Profesor:** David Granados Zafra  
**Entorno de Trabajo:** Terminal Linux / macOS (o WSL2 en Windows) con Python 3.10+, Docker Engine y Docker Compose  
**Modalidad:** Trabajo individual o por parejas en el puesto del aula A124  

---

## 1. Objetivos del Laboratorio

1. **Desmitificar el GIL de CPython:** Medir experimentalmente el impacto del *Global Interpreter Lock* en tareas de cálculo intensivo (*CPU-bound*) frente a tareas bloqueadas por red/disco (*I/O-bound*).
2. **Generación Masiva de Datos Sintéticos:** Implementar un generador paralelo multi-core con `concurrent.futures.ProcessPoolExecutor` capaz de producir **1.000.000 de registros de telemetría IoT** en segundos, midiendo la aceleración (*speedup*) frente al modelo secuencial.
3. **Arquitectura Contenerizada de Ingesta:** Orquestar mediante **Docker Compose** un stack compuesto por un motor de persistencia (MariaDB) y un microservicio de ingesta optimizado por lotes (*batch insert*), aplicando límites estrictos de recursos de CPU y memoria (`cpus`, `mem_limit`).
4. **Persistencia Estricta de Datos:** Validar la inmutabilidad y supervivencia de los datos ante la destrucción total de los contenedores mediante volúmenes nombrados (*Docker Volumes*).
5. **Pruebas de Demanda Crítica (Stress Testing con Locust):** Bombardear el microservicio de ingesta simulando cientos de clientes concurrentes para medir **RPS (Peticiones por Segundo)**, percentiles de latencia (**P50, P95, P99**) y localizar empíricamente el **punto de rotura (*breaking point*)** del contenedor.

---

## 2. Ejercicio 1: El Gran Benchmark del GIL (CPU-Bound vs. Cores)

El objetivo de este ejercicio es demostrar en terminal por qué *"añadir hilos en Python no acelera tareas pesadas de procesamiento de datos"*.

### 2.1. La Tarea Pesada de CPU (`cpu_task.py`)

Crea el archivo `cpu_task.py` con una función matemática de cálculo puro (cifrado y hashing criptográfico SHA-256):

```python
import hashlib

def calcular_hash_pesado(semilla: int) -> str:
    """Calcula 200.000 iteraciones SHA-256 encadenadas (CPU-bound pura)."""
    valor = str(semilla).encode('utf-8')
    for _ in range(200_000):
        valor = hashlib.sha256(valor).digest()
    return valor.hex()
```

### 2.2. Script 1: Ejecución Secuencial Tradicional (`benchmark_secuencial.py`)

```python
#!/usr/bin/env python3
import time
from cpu_task import calcular_hash_pesado

def main():
    tareas = list(range(16))
    print(f"Iniciando procesamiento secuencial de {len(tareas)} tareas...")
    
    t_inicio = time.perf_counter()
    resultados = [calcular_hash_pesado(t) for t in tareas]
    t_fin = time.perf_counter()
    
    tiempo_total = t_fin - t_inicio
    print(f"[SECUENCIAL] Tiempo total: {tiempo_total:.3f} segundos")

if __name__ == "__main__":
    main()
```

### 2.3. Script 2: Concurrencia con Hilos (`benchmark_threads.py`)

```python
#!/usr/bin/env python3
import time
from concurrent.futures import ThreadPoolExecutor
from cpu_task import calcular_hash_pesado

def main():
    tareas = list(range(16))
    print(f"Iniciando procesamiento con 4 HILOS (ThreadPoolExecutor)...")
    
    t_inicio = time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as executor:
        resultados = list(executor.map(calcular_hash_pesado, tareas))
    t_fin = time.perf_counter()
    
    tiempo_total = t_fin - t_inicio
    print(f"[THREADS] Tiempo total: {tiempo_total:.3f} segundos")

if __name__ == "__main__":
    main()
```

### 2.4. Script 3: Paralelismo Real Multi-Proceso (`benchmark_processes.py`)

```python
#!/usr/bin/env python3
import time
from concurrent.futures import ProcessPoolExecutor
from cpu_task import calcular_hash_pesado

def main():
    tareas = list(range(16))
    print(f"Iniciando procesamiento con 4 PROCESOS (ProcessPoolExecutor)...")
    
    t_inicio = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as executor:
        resultados = list(executor.map(calcular_hash_pesado, tareas))
    t_fin = time.perf_counter()
    
    tiempo_total = t_fin - t_inicio
    print(f"[PROCESSES] Tiempo total: {tiempo_total:.3f} segundos")

if __name__ == "__main__":
    main()
```

### 2.5. Medición en Vivo con `htop`

Abre una segunda terminal en paralelo y ejecuta `htop` (o el Monitor de Actividad en macOS):

```bash
python3 benchmark_secuencial.py
python3 benchmark_threads.py
python3 benchmark_processes.py
```

> 📋 **Tabla de Resultados 1 (A rellenar en la memoria):**
>
> | Estrategia | Tiempo Total (s) | Aceleración (*Speedup*) | % Cores activos en `htop` |
> | :--- | :--- | :--- | :--- |
> | Secuencial (1 proceso) | *X.XX s* | 1.00x (Base) | 1 núcleo al 100%, resto al 0% |
> | ThreadPoolExecutor (4 hilos) | *X.XX s* | *?* | *¿Qué observas?* |
> | ProcessPoolExecutor (4 procesos) | *X.XX s* | *?* | 4 núcleos al 100% real |
>
> **Pregunta obligatoria:** Explica detalladamente por qué la versión con hilos no logra acelerar el cálculo e incluso puede tardar más que la secuencial debido al cambio de contexto (*context switching*) del GIL.

---

## 3. Ejercicio 2: Generador Masivo de Datos Sintéticos en Paralelo

Para realizar analítica y pruebas de estrés de Big Data real, necesitamos **millones de registros**. Generar 1.000.000 de registros en un solo hilo de Python es un cuello de botella inaceptable.

### 3.1. Arquitectura del Generador por Chunks (`generador_masivo_iot.py`)

Diseñaremos un generador que divide el objetivo (1.000.000 de eventos IoT) en **chunks de 125.000 registros**, repartiendo la tarea entre los núcleos disponibles del procesador con `ProcessPoolExecutor`.

Crea el archivo `generador_masivo_iot.py`:

```python
#!/usr/bin/env python3
import time
import os
import random
import hashlib
from concurrent.futures import ProcessPoolExecutor

TOTAL_REGISTROS = 1_000_000
NUM_WORKERS = os.cpu_count() or 4
CHUNK_SIZE = TOTAL_REGISTROS // NUM_WORKERS

def generar_chunk_iot(worker_id: int, cantidad: int) -> list:
    """Genera un lote de registros IoT con checksum criptográfico."""
    datos = []
    base_timestamp = 1770000000
    
    for i in range(cantidad):
        sensor_id = random.randint(1000, 9999)
        temperatura = round(random.uniform(15.0, 42.0), 2)
        presion = round(random.uniform(980.0, 1040.0), 2)
        vibracion = round(random.uniform(0.01, 4.50), 3)
        ts = base_timestamp + i
        
        # Checksum de verificación de integridad del dato
        raw_str = f"{sensor_id}|{temperatura}|{presion}|{vibracion}|{ts}"
        checksum = hashlib.sha256(raw_str.encode('utf-8')).hexdigest()[:16]
        
        datos.append((sensor_id, temperatura, presion, vibracion, ts, checksum))
        
    return datos

def main():
    print(f"🚀 Iniciando generación masiva de {TOTAL_REGISTROS:,} registros...")
    print(f"⚙️  Distribución: {NUM_WORKERS} workers paralelos x {CHUNK_SIZE:,} registros/worker")
    
    t_inicio = time.perf_counter()
    
    with ProcessPoolExecutor(max_workers=NUM_WORKERS) as executor:
        # Lanzamos los chunks en paralelo repartiendo a cada worker su rango
        promesas = [executor.submit(generar_chunk_iot, w, CHUNK_SIZE) for w in range(NUM_WORKERS)]
        
        total_generado = 0
        for p in promesas:
            resultado_chunk = p.result()
            total_generado += len(resultado_chunk)
            
    t_fin = time.perf_counter()
    tiempo_total = t_fin - t_inicio
    
    tasa_filas_segundo = total_generado / tiempo_total
    print(f"✅ [ÉXITO] Generados {total_generado:,} registros en {tiempo_total:.2f} segundos.")
    print(f"⚡ Throughput: {tasa_filas_segundo:,.0f} registros/segundo.")

if __name__ == "__main__":
    main()
```

> 📋 **Tabla de Resultados 2:**
> Compara en tu máquina el tiempo de generar 1.000.000 de registros de forma secuencial (`NUM_WORKERS = 1`) frente al número de cores de tu CPU (`NUM_WORKERS = os.cpu_count()`). Calcula el *Speedup* real.

---

## 4. Ejercicio 3: Despliegue del Stack Contenerizado con Docker Compose

Vamos a construir y levantar un entorno de datos completo, desacoplado y con persistencia garantizada.

### 4.1. Estructura de Directorios del Proyecto

Crea la carpeta de trabajo `proyecto_compose/`:

```
proyecto_compose/
├── .env                       <-- Credenciales seguras (excluido de git)
├── docker-compose.yml         <-- Definición de servicios, volúmenes, redes y límites
├── worker/
│   ├── Dockerfile             <-- Imagen basada en python:3.11-slim
│   ├── requirements.txt       <-- pymysql, cryptography
│   └── ingesta_masiva.py      <-- Ingesta paralela y batch insert de 25.000 filas
```

### 4.2. Configuración de Entorno (`.env`)

```ini
MYSQL_ROOT_PASSWORD=secreto_root_bigdata
MYSQL_DATABASE=iot_telemetria
MYSQL_USER=operador_datos
MYSQL_PASSWORD=clave_segura_operador
DB_HOST=database
DB_PORT=3306
```

### 4.3. Orquestador con Límites de Recursos (`docker-compose.yml`)

```yaml
version: '3.8'

services:
  database:
    image: mariadb:10.11
    container_name: bda_mariadb
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: ${MYSQL_DATABASE}
      MYSQL_USER: ${MYSQL_USER}
      MYSQL_PASSWORD: ${MYSQL_PASSWORD}
    volumes:
      - persistencia_mariadb:/var/lib/mysql
    networks:
      - red_interna_datos
    # LÍMITES DE RECURSOS PARA SIMULAR ENTORNO DE PRODUCCIÓN
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 1024M
    healthcheck:
      test: ["CMD", "healthcheck.sh", "--connect", "--innodb_initialized"]
      interval: 5s
      timeout: 3s
      retries: 10

  ingesta_worker:
    build:
      context: ./worker
      dockerfile: Dockerfile
    container_name: bda_ingesta_worker
    depends_on:
      database:
        condition: service_healthy
    env_file:
      - .env
    networks:
      - red_interna_datos
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 1024M

volumes:
  persistencia_mariadb:
    name: volumen_datos_iot

networks:
  red_interna_datos:
    name: red_privada_bigdata
    driver: bridge
```

### 4.4. Dockerfile del Worker (`worker/Dockerfile`)

```dockerfile
FROM python:3.11-slim

# Creamos un usuario no-root por seguridad
RUN groupadd -r bigdata && useradd -r -g bigdata -m appuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ingesta_masiva.py .

USER appuser

CMD ["python", "-u", "ingesta_masiva.py"]
```

### 4.5. Código del Worker con Batch Insert (`worker/ingesta_masiva.py`)

El script se conecta a MariaDB, crea la tabla con índices optimizados e inserta **100.000 registros** en baches de **10.000 registros** mediante `cursor.executemany()`:

```python
import os
import time
import random
import hashlib
import pymysql

DB_HOST = os.getenv("DB_HOST", "database")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_USER = os.getenv("MYSQL_USER", "operador_datos")
DB_PASS = os.getenv("MYSQL_PASSWORD", "clave_segura_operador")
DB_NAME = os.getenv("MYSQL_DATABASE", "iot_telemetria")

def conectar():
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME,
        autocommit=False
    )

def main():
    print("⏳ Conectando con MariaDB...")
    conn = conectar()
    cursor = conn.cursor()
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS lecturas_iot (
        id INT AUTO_INCREMENT PRIMARY KEY,
        sensor_id INT NOT NULL,
        temperatura FLOAT NOT NULL,
        presion FLOAT NOT NULL,
        vibracion FLOAT NOT NULL,
        ts BIGINT NOT NULL,
        checksum VARCHAR(16) NOT NULL,
        creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_sensor (sensor_id),
        INDEX idx_ts (ts)
    ) ENGINE=InnoDB;
    """)
    conn.commit()
    print("✓ Tabla 'lecturas_iot' verificada/creada.")

    TOTAL_INGESTA = 100_000
    BATCH_SIZE = 10_000
    
    print(f"📦 Iniciando ingesta masiva por lotes de {TOTAL_INGESTA:,} registros (Batch={BATCH_SIZE:,})...")
    t_inicio = time.perf_counter()
    
    for lote in range(0, TOTAL_INGESTA, BATCH_SIZE):
        registros_lote = []
        for i in range(BATCH_SIZE):
            sid = random.randint(100, 999)
            temp = round(random.uniform(20.0, 38.0), 2)
            pres = round(random.uniform(990.0, 1030.0), 2)
            vib = round(random.uniform(0.1, 3.0), 3)
            ts = 1770000000 + lote + i
            chk = hashlib.md5(f"{sid}{temp}{ts}".encode()).hexdigest()[:16]
            registros_lote.append((sid, temp, pres, vib, ts, chk))
            
        sql = "INSERT INTO lecturas_iot (sensor_id, temperatura, presion, vibracion, ts, checksum) VALUES (%s, %s, %s, %s, %s, %s)"
        cursor.executemany(sql, registros_lote)
        conn.commit()
        print(f"  -> Lote insertado: {lote + BATCH_SIZE:,} / {TOTAL_INGESTA:,} registros")
        
    t_fin = time.perf_counter()
    conn.close()
    
    print(f"🎉 Ingesta masiva finalizada en {t_fin - t_inicio:.2f} segundos.")

if __name__ == "__main__":
    main()
```

### 4.6. Prueba de Persistencia Estricta

1. Levanta el stack: `docker compose up -d --build`
2. Monitoriza con `docker stats` en una segunda terminal.
3. Comprueba el recuento:
   ```bash
   docker exec -it bda_mariadb mariadb -u operador_datos -pclave_segura_operador iot_telemetria -e "SELECT count(*) FROM lecturas_iot;"
   ```
4. **Prueba destructiva:** Ejecuta `docker compose down`.
5. Vuelve a levantar la base de datos: `docker compose up -d database`.
6. Verifica que los 100.000 registros persisten intactos en el volumen `volumen_datos_iot`.

---

## 5. Ejercicio 4: Stress Testing y Demanda Crítica con Locust

¿Cómo sabemos si nuestra arquitectura resiste una oleada masiva de 500 sensores enviando datos concurrentemente por segundo?

### 5.1. La API de Ingesta Rápida (`api/server.py`)

Creamos un endpoint ligero con FastAPI/Uvicorn para recibir telemetría:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class LecturaSensor(BaseModel):
    sensor_id: int
    temperatura: float
    presion: float

@app.post("/api/v1/telemetria")
def recibir_telemetria(datos: LecturaSensor):
    # Simula validación e inserción rápida en buffer
    return {"status": "ok", "sensor_id": datos.sensor_id}

@app.get("/health")
def health():
    return {"status": "healthy"}
```

### 5.2. Definición del Test de Carga con Locust (`locustfile.py`)

Crea el archivo `locustfile.py`:

```python
import random
from locust import HttpUser, task, between

class SensorIoTUser(HttpUser):
    # Cada sensor simulado espera entre 0.1 y 0.5 segundos entre envíos
    wait_time = between(0.1, 0.5)

    @task(5)
    def enviar_telemetria(self):
        payload = {
            "sensor_id": random.randint(100, 999),
            "temperatura": round(random.uniform(18.0, 40.0), 2),
            "presion": round(random.uniform(995.0, 1025.0), 2)
        }
        self.client.post("/api/v1/telemetria", json=payload)

    @task(1)
    def comprobar_salud(self):
        self.client.get("/health")
```

### 5.3. Lanzamiento y Monitorización del Estrés

1. Instala Locust: `pip install locust`
2. Ejecuta el test apuntando a la API:
   ```bash
   locust -f locustfile.py --host http://localhost:8000
   ```
3. Abre tu navegador en `http://localhost:8089`.
4. Configura el escenario de estrés:
   * **Number of users:** `200`
   * **Ramp up (users started/second):** `20`
5. Pulsa **Start swarming** y observa en tiempo real:
   * **RPS:** Peticiones totales por segundo.
   * **Response Time (ms):** Comprueba los percentiles **50% (mediana)**, **95%** y **99%**.
   * **Fails (%):** Si aumentas a 1.000 usuarios, ¿en qué momento empiezan a aparecer fallos de conexión o respuestas HTTP 500/502?

> 📋 **Tabla de Resultados 3 (Stress Testing):**
>
> | Usuarios Concurrentes | RPS Promedio | Latencia Mediana (ms) | Latencia P95 (ms) | % Fallos |
> | :--- | :--- | :--- | :--- | :--- |
> | 50 usuarios | | | | 0% |
> | 200 usuarios | | | | |
> | 500 usuarios | | | | |
> | 1.000 usuarios (Saturación) | | | | *(Breaking Point)* |

---

## 6. Análisis Teórico Crítico: Locust vs. Gatling en Big Data

En la memoria de entrega, responde razonadamente a la siguiente cuestión de ingeniería:

> **Pregunta de Arquitectura:**  
> Locust está escrito en Python y es excelente para definir escenarios basados en comportamiento y código legible. Sin embargo, para pruebas de estrés extremo en sistemas distribuidos tipo Spark, Kafka o Cassandra que procesan **más de 50.000 peticiones por segundo por nodo**, se suele recurrir a **Gatling** (desarrollado en Scala/Java sobre la JVM).  
> **Explica por qué la arquitectura de actores de Akka/Netty en Gatling y la ausencia de GIL en la JVM permiten generar órdenes de magnitud más carga en un solo host que Locust.**

---

## 7. Entregables y Criterios de Evaluación

Cada estudiante entregará en **Aules FP** un archivo comprimido `Lab01_BDA_Nombre_Apellido.zip` con:

1. **Memoria Técnica en PDF:**
   - Tabla de resultados del GIL con capturas de `htop` y explicación teórica.
   - Tabla del Generador Masivo (Speedup secuencial vs paralelo multi-core).
   - Captura de terminal demostrando la persistencia de los 100.000 registros en MariaDB tras ejecutar `docker compose down` y recrear el contenedor.
   - Captura del dashboard de Locust con las gráficas de RPS y tabla de percentiles P95/P99.
   - Respuesta técnica a la comparativa Locust vs. Gatling.
2. **Código Fuente:** Directorio `proyecto_compose/` completo con los scripts, `Dockerfile`, `docker-compose.yml` y `locustfile.py`.

### Rúbrica de Calificación (Sobre 10 Puntos):
* **2.0 pts:** Análisis empírico del GIL y diagnóstico de uso de cores en `htop`.
* **2.5 pts:** Generador masivo sintético con `ProcessPoolExecutor` y cálculo de speedup.
* **2.5 pts:** Configuración correcta del stack Docker Compose, límites de recursos y persistencia estricta demostrada.
* **2.0 pts:** Ejecución del test de estrés con Locust, captura de percentiles y detección del punto de saturación.
* **1.0 pto:** Análisis teórico de arquitecturas de stress testing (Locust vs Gatling / JVM).
