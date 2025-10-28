# 🧠 Chatbot Oliva – Asistente Virtual Turístico de La Oliva

![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-009688?logo=fastapi)
![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![Docker](https://img.shields.io/badge/Dockerized-Yes-0db7ed?logo=docker)
[![License: CC BY-NC-ND 4.0](https://img.shields.io/badge/License-CC_BY--NC--ND_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc-nd/4.0/)
![LLM](https://img.shields.io/badge/Model-Llama3.2--1B--Instruct-orange)

## 📍 Descripción general

**Chatbot Oliva** es un asistente virtual turístico desarrollado para el municipio de **La Oliva (Fuerteventura, Islas Canarias)**.  
Su propósito es ofrecer respuestas **contextualizadas y multilingües** sobre puntos de interés, historia, playas, arquitectura y eventos, a partir de datos oficiales estructurados en una arquitectura **RAG (Retrieval-Augmented Generation)**.

El sistema combina la generación de lenguaje natural mediante **Ollama** (modelo Llama 3.2 1B Instruct) con **Qdrant**, **ElasticSearch** y **Redis** para lograr una experiencia fluida, rápida y con memoria conversacional.

---

## 🧩 Arquitectura general

![Diagrama](./Diagrama_Chatbot.drawio)
# TODO: A completar una vez se finalice el desarrollo (Diagrama del proyecto)

**Componentes principales:**
- **FastAPI** → API principal que orquesta las consultas y sirve el modelo.
- **Ollama** → Servidor LLM local (modelo *Llama 3.2-1B-Instruct*).
- **Qdrant** → Base de datos vectorial para búsqueda semántica por similitud del coseno.
- **ElasticSearch** → Motor de búsqueda textual y categorizada.
- **Redis** → Caché de contexto y memoria conversacional temporal.
- **Docker Compose** → Orquestación de contenedores para todos los servicios.

---

## ⚙️ Flujo de consulta

1. El usuario formula una pregunta en la web.  
2. La API recibe la consulta y genera su **embedding** con `fastembed`.  
3. Se ejecutan búsquedas paralelas en:
   - **Qdrant** → similitud semántica.
   - **ElasticSearch** → coincidencia exacta o por *keywords*.  
4. Según la similitud o el tipo de resultado, el orquestador RAG:
   - Recupera la ficha correspondiente (pueblo, playa, evento…),
   - Muestra opciones relevantes,
   - O redirige la conversación al modelo LLM para diálogo general.  
5. Las respuestas se devuelven en **streaming** mediante `StreamingResponse`.  
6. Redis almacena el contexto conversacional para mantener coherencia.

---

## 🧱 Estructura del proyecto

```
Proyecto_Chatbot_Oliva/
├── API_FastAPI/
│   ├── main.py                         # API principal (FastAPI)
│   ├── funciones_RAG.py                # Orquestación RAG (retrieval, cache, LLM)
│   ├── funciones_datos.py              # Limpieza, embeddings y gestión de datos
│   ├── funciones_elasticsearch.py      # Inserción y consultas en ElasticSearch
│   ├── funciones_qdrant.py             # Inserción y consultas en Qdrant
│   ├── funciones_ollama.py             # Comunicación con Ollama (streaming, extracción de campos)
│   ├── funciones_redis.py              # Cacheo, recuperación y gestión de contexto conversacional
│   │
│   ├── datos/                          # Carpeta con los datos originales y logs
│   │   ├── Datos_Chatbot_La_Oliva.xlsx        # Dataset Excel con toda la información turística
│   │   ├── inventario_web.geojson             # Inventario geográfico de elementos turísticos
│   │   └── log_consultas.parquet              # Registro de consultas realizadas por los usuarios
│   │
│   ├── Test_Funciones/                 # Carpeta de tests unitarios
│   │   ├── __init__.py
│   │   ├── __pycache__/                # Archivos compilados Python
│   │   ├── test_funciones_datos.py           # Tests de funciones de datos
│   │   ├── test_funciones_elasticsearch.py   # Tests de integración con ElasticSearch
│   │   ├── test_funciones_ollama.py          # Tests de funciones de Ollama
│   │   ├── test_funciones_qdrant.py          # Tests de Qdrant
│   │   ├── test_funciones_RAG.py             # Tests del orquestador RAG
│   │   ├── test_funciones_redis.py           # Tests de Redis (cacheo, recuperación, borrado)
│   │   └── unittest_cheatsheet.md            # Guía rápida de unittest para desarrolladores
│
├── docker-compose.yaml                 # Orquestación de contenedores (API, Redis, Qdrant, ES, Ollama)
├── olivIA_fastapi.Dockerfile           # Dockerfile del backend (FastAPI)
├── olivIA_ollama.Dockerfile            # Dockerfile del modelo LLM Ollama
│
├── consultas_data/                     # Carpeta con logs y resultados de consultas
├── es_data/                            # Datos indexados por idioma
├── qdrant_data/                        # Datos vectoriales para Qdrant
├── redis_data/                         # Datos cacheados de Redis
├── ollama_data/                        # Configuración y modelos de Ollama
│
├── excel_to_json.ipynb                 # Notebook de conversión y análisis de datos
├── Elastic_test.ipynb                  # Notebook de pruebas con ElasticSearch
├── interfaz_testeo_stream.py           # Interfaz de prueba local (streaming)
├── Diagrama_Chatbot.drawio             # Diagrama de arquitectura del chatbot
├── Memoria Chatbot - Roi.docx          # Documento de memoria técnica del proyecto
├── locustfile.py                       # Script de pruebas de carga
├── test_concurrencia.jmx               # Pruebas de concurrencia JMeter
├── fastapi_health_cookie.jmx           # Pruebas de healthcheck API
├── oli_concurrencia.jmx                # Pruebas de concurrencia para Ollama
├── plantilla.txt                       # Plantilla auxiliar (para prompts o test)
├── .gitignore                          # Archivos y carpetas ignoradas por Git
└── README.md                           # Documentación principal del proyecto
```

---

## 🚀 Despliegue local con Docker

### 1️⃣ Requisitos previos
- **Docker Desktop** (Windows/Mac) o **Docker Engine** (Linux)
- **Python 3.11+** (solo si se desea ejecutar sin contenedores)

### 2️⃣ Clonar el repositorio
```bash
git clone https://github.com/<tu_usuario>/Chatbot_Oliva.git
cd Chatbot_Oliva
```

### 3️⃣ Arrancar los contenedores
```bash
docker-compose up --build
```

Esto lanzará:
- `FastAPI` en **http://localhost:8000**
- `Ollama` en **http://localhost:11434**
- `Qdrant`, `Redis` y `ElasticSearch` en red interna Docker.

### 4️⃣ Probar el endpoint
```bash
curl -X POST "http://localhost:8000/olviaAI_STREAM_es"      -H "Content-Type: application/json"      -d '{"consulta":"Quiero conocer playas bonitas","idioma":"esp"}'
```

---

## 💾 Bases de datos

| Servicio        | Descripción | Puerto |
|-----------------|--------------|--------|
| **Qdrant**      | Búsqueda semántica (embeddings) | `6333` |
| **ElasticSearch** | Indexación textual y categorización | `9200` |
| **Redis**       | Caché de contexto y memoria | `6379` |

---

## 🧠 Modelo LLM

- **Modelo:** `Llama-3.2-1B-Instruct`
- **Proveedor:** [Ollama](https://ollama.ai)
- **Licencia:** Llama 3.2 Community License
- **Modo:** CPU-friendly con `keep_alive=-1` para mantener el modelo cargado.

---

## 🧮 Arquitectura RAG

El sistema emplea una arquitectura **Retrieval-Augmented Generation**, donde:
- Los **embeddings** son gestionados por `fastembed` y almacenados en **Qdrant**.
- Los metadatos enriquecidos (historia, gastronomía, etc.) se indexan en **ElasticSearch**.
- Redis mantiene el **contexto conversacional temporal** para mantener coherencia entre turnos.

---

## 📊 Métricas y logging

Cada interacción se registra en un archivo **Parquet**:
```
/app/datos/log_consultas.parquet
```
Con los campos:
- `timestamp`, `user_query`, `qdrant_score`, `response_type`, `user_id`, `idioma`.

---

## 🔒 Privacidad

El chatbot no almacena información personal.  
Los `user_id` se generan mediante `uuid5` a partir de la IP del cliente y no permiten identificar usuarios individuales.

---

## 🧪 Pruebas de rendimiento

# TODO: Terminar los test y adjuntarlos en el readme al terminar el desarrollo.

El proyecto incluye scripts de estrés y concurrencia:
- `locustfile.py`  
- `fastapi_health_cookie.jmx`  
- `oli_concurrencia.jmx`

Estas herramientas permiten medir el rendimiento y la escalabilidad de la API.

---

## 🧰 Tecnologías principales

| Tecnología | Rol |
|-------------|-----|
| **Python 3.11** | Lenguaje principal |
| **FastAPI** | Framework backend |
| **Ollama + Llama3.2-1B** | Motor generativo |
| **Qdrant** | Base de datos vectorial |
| **ElasticSearch 8** | Búsqueda semántica y categórica |
| **Redis** | Caché de contexto |
| **Docker Compose** | Orquestación de microservicios |

---

## 📚 Autor

Proyecto desarrollado por **Roi Pereira Fiuza**  
📧 *rperfiu@gesplan.es*  
