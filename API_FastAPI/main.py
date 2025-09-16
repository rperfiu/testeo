import os
import asyncio
import logging
import requests
import httpx
import redis.asyncio as aioredis
import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from contextlib import asynccontextmanager
from fastapi.responses import StreamingResponse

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

# Cliente Qdrant
QDRANT_client = QdrantClient(url="http://qdrant:6333")

UMBRAL_SIMILITUD = 0.6

# Modelo embedder usado
encoder_name = "sentence-transformers/all-MiniLM-L6-v2"
dense_embedding_model = TextEmbedding(model_name=encoder_name)
# Modelo usado
modelo_ollama = "olivIA:latest"
# Cliente redis
r = aioredis.Redis(host= REDIS_HOST, port= REDIS_PORT, db=0)
# Extraccion de datos del Geojson en donde encontramos las fichas.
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
        _ = list(dense_embedding_model.embed("warmup"))[0]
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
    await insert_qdrant_data(QDRANT_client,
                             dense_embedding_model,
                             geojson_data)
    
    # --- Generacion e insercion de la Ficha de la Oliva en base a los datos insertados
    print('📥 Insertando ficha de La Oliva')
    await ficha_actualizada_LA_OLIVA(QDRANT_client,
                                     dense_embedding_model)
    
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

# Endpoint idioma --> ES
@app.post("/olviaAI_es")
async def limited_endpoint_post(request: Request):
    # Extraccion de la consulta del usuario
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
    
    
    print(f"Consulta recibida: {consulta}")
    
    # Ejecucion controlada por el semaphore
    async with semaphore:
        try: 
            consulta_formateada = {"role": "user", "content": consulta}
            # Embedding de la consulta
            consulta_embedded = list(dense_embedding_model.embed(consulta))[0]
            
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
        except Exception as e:
            print(f'Error en la consulta a Qdrant : {e}')
            return JSONResponse(status_code=400, content={"error": f"Problema en la consulta a Qdrant --{e}"})

        if consulta_hits.points[0].score < UMBRAL_SIMILITUD:
            # Sin resultados → fallback directo
            mensaje_fallback = "No encontré resultados en la base de datos. ¿Podrías especificar un poco más tu pregunta?"
            fallback_formateado = fallback_formateado = {"message": {
                                                                "role": "assistant",
                                                                "content": mensaje_fallback
                                                                }}
            await insercion_modicificacion_redis(r, session_id, consulta_formateada, fallback_formateado)
            return JSONResponse(content={"message": mensaje_fallback})
            
        punto = consulta_hits.points[0]
        contexto_recuperado = format_context(punto.payload)
        
        try:
            # Recuperacion conversacion de chat
            conversacion = await r.lrange(f"session:{session_id}:chat", -2,-1)
            conversacion = [json.loads(m.decode("utf-8")) for m in conversacion]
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
        # ------ REDIS
        await insercion_modicificacion_redis(r,
                                       session_id,
                                       consulta_formateada,
                                       respuesta)

        return JSONResponse(content={"message": respuesta["message"]["content"]})

# Endpoint en stream idioma --> ES 
@app.post("/olviaAI_STREAM_es")
async def olviaAI_stream_es(request: Request):
    try:
        data = await request.json()
    except:
        return JSONResponse(status_code=400,content={"error": "El body no es un JSON válido"})
    
    consulta = data.get("consulta")
    if not consulta:
        return JSONResponse(
            status_code=400,
            content={"error": "Falta el campo 'consulta' en el JSON"}
        )
    # session_id de la cookie
    try:
        session_id = request.cookies.get("session_id")
    except:
        return JSONResponse(status_code=400, content={"error": "No existe session_id en la cookie"})    
    # Embedding consulta
    try: 
        consulta_formateada = {"role": "user", "content": consulta}
        consulta_embedded = list(dense_embedding_model.embed(consulta))[0]
            
    except Exception as e:
        print(f'Error en la generacion de embeddings : {e}')
        return JSONResponse(status_code=400, content={"error": f"Problema en la generacion de embeddings --{e}"})
    try:
        # Se obtiene la similitud mas alta usando el titulo y la descripcion
        # Solo se trae 1 elemento
        consulta_hit, score = await buscar_contexto_ES(consulta_embedded,
                           QDRANT_client)
    except Exception as e:
        print(f'Error en la consulta a Qdrant : {e}')
        return JSONResponse(status_code=400, content={"error": f"Problema en la consulta a Qdrant --{e}"})
    
    #if consulta_hits.points[0].score < UMBRAL_SIMILITUD:
    if score < UMBRAL_SIMILITUD:
        RAG_behaviour = 'Conversacional'
        print(score,RAG_behaviour,consulta_hit['titulo'])
        #print('\n')
        #print(consulta_hit['titulo'])
        #print(consulta_hit['descripcion'])
    else:
        RAG_behaviour = 'Retrieval'
        print(score,RAG_behaviour,consulta_hit['titulo'])
        #print('\n')
        #print(consulta_hit['titulo'])
        #print(consulta_hit['descripcion'])
    
    contexto_recuperado = consulta_hit

    try:
        # Recuperacion conversacion de chat ---- 2 interacciones unicamente
        conversacion = await r.lrange(f"session:{session_id}:chat", -2,-1) # EXPLORAR LA IDEA DE INCREMENTAR EN 2 MAS LAS INTERACCCIONES.
        conversacion = [json.loads(m.decode("utf-8")) for m in conversacion]

    except Exception as e:
        print(f'Error en la recuperacion de la conversacion : {e}')
        return JSONResponse(status_code=400, content={"error": f"Problema en la recuperacion de la conversacion --{e}"})

    # Generador que produce solo el contenido
    async def event_generator():
        # Buffer para guardar el mensaje en stream
        buffer = {"role": "assistant", "content": ""}
        async with semaphore:
            async for chunk in olivai_response_stream(
                OLLAMA_HOST,
                OLLAMA_PORT,
                modelo_ollama,
                consulta,
                contexto_recuperado,
                conversacion,
                RAG_behaviour
            ):
                content = chunk.get("message", {}).get("content", "")
                buffer["content"] += content
                yield json.dumps(chunk) + "\n"

        # Insercion del buffer formateado como la respuesta del modelo       
        await insercion_modicificacion_redis(r, session_id, consulta_formateada, {"message": buffer})

    return StreamingResponse(event_generator(), media_type="application/json")

