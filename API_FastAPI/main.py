import os
import asyncio
import logging
import requests
import redis.asyncio as aioredis
import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from contextlib import asynccontextmanager

from fastembed.rerank.cross_encoder import TextCrossEncoder
from fastembed import TextEmbedding

from funciones_ollama import *
from funciones_qdrant import *
from funciones_redis import *

# Variables de entorno para facilitar la comunicacion entre contenedores (Declarados en el docker-compose.yaml)
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "ollama")
OLLAMA_PORT = int(os.getenv("OLLAMA_PORT"))

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT"))

QDRANT_HOST = os.getenv("QDRANT_HOST", "qdrant")
QDRANT_PORT = int(os.getenv("QDRANT_PORT"))

# QDRANT
QDRANT_client = QdrantClient(url="http://qdrant:6333")

encoder_name = "sentence-transformers/all-MiniLM-L6-v2"
dense_embedding_model = TextEmbedding(model_name=encoder_name)

modelo_ollama = "llama3:latest"
r = aioredis.Redis(host= REDIS_HOST, port= REDIS_PORT, db=0)

with open('./inventario_web.geojson', 'r', encoding='utf-8') as f:
    geojson_data = json.load(f)

# Iniciar los modelos al arrancar la API
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        # Esto dispara la descarga si no están en cache
        encoder_name = "sentence-transformers/all-MiniLM-L6-v2"
        dense_embedding_model = TextEmbedding(model_name=encoder_name)
        # Fuerzo la ejecucion del modelo a modo de validacion.
        _ = list(dense_embedding_model.query_embed("warmup"))[0]
        print("✅ Modelos precargados en el startup de FastAPI")

    except Exception as e:
        print(f'Error en la inicializacion de los modelos : {e}')

    # --- warmup de Ollama con keep_alive indefinido ---
    print('🔥 Arrancando Ollama')
    await warmup_ollama_requests(OLLAMA_HOST=OLLAMA_HOST,
                                 OLLAMA_PORT=OLLAMA_PORT,
                                 model=modelo_ollama)

    # --- Insercion de datos en Qdrant a partir del geo_json ---
    print('📥 Insertando datos en Qdrant')
    await insert_qdrant_data(QDRANT_client,dense_embedding_model ,geojson_data)
    
    # 🔑 Aquí FastAPI arranca de verdad
    yield

    # 🔑 Aquí se ejecuta al cerrar la API
    print("👋 FastAPI apagándose…")

# Activacion de la API: uvicorn Test_FastApi:app --reloads
app = FastAPI(lifespan=lifespan)
semaphore = asyncio.Semaphore(1)  # Permite solo 1 tareas concurrente para que Ollama no se sature

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/semaphore")
async def limited_endpoint_post(request: Request):
    try:
        data = await request.json()
    except:
        return JSONResponse(
            status_code=400,
            content={"error": "El body no es un JSON válido"}
        )
    
    consulta = data.get("consulta")
    if not consulta:
        return JSONResponse(
            status_code=400,
            content={"error": "Falta el campo 'consulta' en el JSON"}
        )
    
    try:
        # Extraccion del sesion del usuario
        session_id = request.cookies.get("session_id")
    except:
        return JSONResponse(status_code=400, content={"error": "No existe session_id en la cookie"})
    
    # Extraccion de la consulta del usuario
    consulta = data["consulta"]
    print(f"Consulta recibida: {consulta}")
    
    # Ejecucion controlada por el semaphore
    async with semaphore:
        try:
            # Embedding de la consulta
            consulta_embedded = list(dense_embedding_model.embed(consulta))[0]
            # Analizar los scores obtenidos y posteriormente ejecutar el FALLBACK
            # -- TODO
        except Exception as e:
            print(f'Error en la generacion de embeddings : {e}')
            return JSONResponse(status_code=400, content={"error": f"Problema en la generacion de embeddings --{e}"})
        try:
            consulta_hits = QDRANT_client.query_points(
                    collection_name="LA_OLIVA",
                    using="texto_es",
                    query=consulta_embedded,
                    with_payload=True,
                    limit=1
                )
            # Texto formateado de los distintos campos del payload recuperado
            contexto_recuperado = format_context(consulta_hits.points[0].payload)
            print(contexto_recuperado)
        except Exception as e:
            print(f'Error en la consulta a Qdrant : {e}')
            return JSONResponse(status_code=400, content={"error": f"Problema en la consulta a Qdrant --{e}"})
        try:
            # Recuperacion conversacion de chat
            conversacion = await r.lrange(f"session:{session_id}:chat", 0,-1)
            conversacion = [json.loads(m.decode("utf-8")) for m in conversacion]

            # Armo el contexto como mensaje de sistema
            contexto_formateado = {
                "role": "system",
                "content": f"Contexto recuperado:\n{contexto_recuperado}"
            }

            # Verificar si ya está en la conversación
            if not any(m["role"] == "system" and m["content"] == contexto_formateado["content"] for m in conversacion):
                # Guardar el contexto en Redis
                await r.rpush(f"session:{session_id}:chat", json.dumps(contexto_formateado))
                conversacion.append(contexto_formateado)

        except Exception as e:
            print(f'Error en la recuperacion de la conversacion : {e}')
            return JSONResponse(status_code=400, content={"error": f"Problema en la recuperacion de la conversacion --{e}"})
        
        # Llamada al modelo
        respuesta = await run_in_threadpool(olivai_response,
                                            OLLAMA_HOST,
                                            OLLAMA_PORT,
                                            modelo_ollama,
                                            consulta,
                                            contexto_recuperado,
                                            conversacion)
        
        print(f'Respuesta: {respuesta["message"]["content"]}')
        
        consulta_formateada = {"role": "user", "content": consulta}

        # ------ REDIS
        insercion_modicificacion_redis(r,
                                       session_id,
                                       consulta_formateada,
                                       respuesta)

        return JSONResponse(content={"message": respuesta["message"]["content"]})
