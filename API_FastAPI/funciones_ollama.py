import asyncio
import requests
import httpx
import json
import unicodedata

async def warmup_ollama_requests(OLLAMA_HOST, OLLAMA_PORT, model: str, prompt: str = "warmup", retries: int = 10, backoff_sec: float = 1.0):
    """Funcion para la primera ejecucion de ollama el modelo se quede siempre activo"""

    url = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,     # <-- requerido en /api/generate
        "stream": False,
        "keep_alive": -1,     # <-- nivel top, numérico
    }

    def _post():
        return requests.post(url, json=payload)

    last_err = None
    for attempt in range(1, retries + 1):
        try:
            resp = await asyncio.to_thread(_post)  # no bloquear el loop
            resp.raise_for_status()
            # opcional: validar respuesta
            _ = resp.json()
            print(f"🔥 Ollama warmup OK (intento {attempt})")
            return
        except Exception as e:
            last_err = e
            await asyncio.sleep(backoff_sec)
    print(f"[ERROR] Warmup de Ollama falló tras {retries} intentos: {last_err}")

def olivai_response(OLLAMA_HOST, OLLAMA_PORT, modelo_ollama: str, consulta: str, contexto_recuperado: str, conversacion: list) -> dict:
    """
    Llama a la API de Ollama sin streaming y devuelve la respuesta completa como string.
    """

    messages = conversacion + [
        {"role": "system", "content": f"Contexto recuperado:\n{contexto_recuperado}"},
        {"role": "user", "content": f"{consulta}"}
        ]
    
    payload = {
        "model": modelo_ollama,
        "stream": False,     
        "messages": messages
    }

    try:
        print(messages)
        response = requests.post(f"http://{OLLAMA_HOST}:{OLLAMA_PORT}/api/chat", json=payload)
        response.raise_for_status()
        return response.json() 

    except requests.exceptions.RequestException as e:
        return f"[ERROR] Error al conectar con Ollama: {str(e)}"
    except Exception as e:
        return f"[ERROR] Error inesperado: {str(e)}"
    
def format_context(payload: dict) -> str:
    """
    Convierte el payload recuperado de Qdrant en un texto legible para el LLM.
    """
    parts = []
    try:
        # Si existe título
        if "titulo" in payload:
            parts.append(f"TITULO: {payload['titulo']}")
        # Si existe descripción
        if "descripcion" in payload:
            parts.append(f"DESCRIPCION: {payload['descripcion']}")
    except Exception as e:
        raise(f'Error en format_context: {e}')
    return "\n".join(parts)

async def olivai_response_stream(OLLAMA_HOST, OLLAMA_PORT, modelo_ollama: str,
                                  consulta: str, contexto_recuperado: dict, conversacion: list, RAG_behaviour: str):
    """
    Llama a la API de Ollama en modo streaming y va devolviendo los chunks de la respuesta.
    Generador async que produce dicts con partes del mensaje.
    """
    consulta_limpia = unicodedata.normalize('NFD', consulta.lower()).strip()

    if RAG_behaviour == 'Retrieval':
        # Pregunta sobre ubicacion ----> Enlace maps
        if any(word in consulta_limpia for word in ["ubicacion", "localizacion","donde esta", "donde estan", "como llegar", "donde se situa", "Donde se encuentran"]):
            ubicacion = f"Puede acceder al enlace {contexto_recuperado['enlace_maps']}. \n\n Esto le facilitará las indicaciones para llegar y la distancia a la que se encuentra actualmente."
            respuesta_formateada = {"message": {"role": "assistant", "content": ubicacion}}
            yield respuesta_formateada
            return
        else:
            system_msg = {"role": "system", "content": f"Contexto recuperado:\n{format_context(contexto_recuperado)}"}
    elif RAG_behaviour == 'Conversacional':  # Conversacional
        system_msg = {"role": "system", "content": "Conversa escuetamente con el usuario."}

    messages = conversacion + [
        system_msg,
        {"role": "user", "content": consulta}
    ]

    payload = {
        "model": modelo_ollama,
        "stream": True,
        "messages": messages
    }

    url = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}/api/chat"

    async with httpx.AsyncClient() as client:
        async with client.stream("POST", url, json=payload, timeout=None) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        yield chunk
                    except Exception as e:
                        yield {"error": f"Error parseando chunk: {str(e)}"}

    
