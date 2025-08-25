import os
import asyncio
import requests
import redis.asyncio as aioredis
import json
import time
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.responses import StreamingResponse
from fastapi.concurrency import run_in_threadpool

# Variables de entorno para facilitar la comunicacion entre contenedores (Declarados en el docker-compose.yaml)
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "ollama")
OLLAMA_PORT = int(os.getenv("OLLAMA_PORT"))

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT"))

OLLAMA_API_URL = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}/api/generate"


# Conectar a Redis
r = aioredis.Redis(host= REDIS_HOST, port= REDIS_PORT, db=0)


def olivai_response(prompt: str, historial: list) -> str:
    """
    Llama a la API de Ollama sin streaming y devuelve la respuesta completa como string.
    """
    payload = {
        "model": "llama3.2:1b",
        "prompt": prompt,
        "stream": False,
        "system": "Te llamas Ayoze del buque y eres un asistente virtual experto en la Oliva en Fuerteventura en las islas canarias. Responde de manera clara y amigable",
        "temperature": 0.3,
        "messages": historial
    }

    try:
        response = requests.post(OLLAMA_API_URL, json=payload)
        response.raise_for_status()
        data = response.json()
        # Asumiendo que la respuesta está en la clave "response"
        return data.get("response", "")

    except requests.exceptions.RequestException as e:
        return f"[ERROR] Error al conectar con Ollama: {str(e)}"
    except Exception as e:
        return f"[ERROR] Error inesperado: {str(e)}"

# Activacion de la API: uvicorn Test_FastApi:app --reloads
app = FastAPI()
semaphore = asyncio.Semaphore(1)  # Permite solo 1 tareas concurrente para que Ollama no se sature

@app.post("/semaphore")
async def limited_endpoint_post(request: Request):
    try:
        data = await request.json()
    except:
        # Validacion de formato correcto en el JSON
        return JSONResponse(status_code=400, content={"error": "Falta el campo 'prompt' en el JSON"})
    
    try:
        # Extraccion del sesion del usuario
        session_id = request.cookies.get("session_id")
    except:
        return JSONResponse(status_code=400, content={"error": "No existe session_id en la cookie"})
    
    # Extraccion de la consulta del usuario
    consulta = data["prompt"]

    


    async with semaphore:

        # Recuperacion historial de chat
        historial = await r.lrange(f"session:{session_id}:chat", 0,-1)
        historial = [json.loads(m.decode("utf-8")) for m in historial]

        # Llamada al modelo
        respuesta = await run_in_threadpool(olivai_response, consulta, historial)

        consulta_formateada = {"role": "user", "content": consulta}
        # Se guarda la consulta, sea nueva o parte de una conversacion existente                                    
        await r.rpush(f"session:{session_id}:chat", json.dumps(consulta_formateada))
        respuesta_formateada = {"role": "assistant", "content": respuesta}
        
        # Guardado de la respues del modelo
        await r.rpush(f"session:{session_id}:chat", json.dumps(respuesta_formateada))

        # Limitacion a 10 ultimos mensajes
        await r.ltrim(f"session:{session_id}:chat", -10, -1)

        # Expira en 15 minutos, pero cada vez que el usuario escriba de nuevo se resetea.
        await r.expire(f"session:{session_id}:chat", 900)  

        return JSONResponse(content={"message": respuesta})
