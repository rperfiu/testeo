import asyncio
import requests
import httpx
import json
import unicodedata

from funciones_redis import insercion_objecto_redis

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

def detectar_contexto(consulta: str, contexto: dict):

    consulta = consulta.lower()

    titulo = contexto.get("titulo", "este lugar")
    contexto_payload = formateador_objeto_cacheado(contexto.get('payload_json'))

    # --- Palabras clave para trazear ---
    palabras_clave_dict = {
        "historia": ["historia", "origen"],
        "oferta gastronomica": ["gastronomia", "comida", "papeo"],
        "ubicacion": ["ubicacion", "donde", "localizacion", "como llegar"],
        "playas": ["playa", "playas"],
        "recomendaciones": ["recomendar", "recomendaciones", "que visitar", "recomendarias"],
    }
    
    # Si no hay payload válido
    if not contexto_payload or not isinstance(contexto_payload, dict):
        return {
            "modo": "pregunta_validacion",
            "message": {
                "role": "system",
                "content": f"No hay contexto suficiente todavía. ¿Quieres que te hable de {contexto_payload['campos_interes']}?"
            }
        }

    # --- Búsqueda automática según consulta ---
    for k, v in palabras_clave_dict.items():
        if any(k in consulta for k in v) and k in contexto_payload:
            return {
                "message": {
                    "role": "system",
                    "content": f"{k} de {titulo} ({k}): {contexto_payload[k]}"
                }
            }
        
    # fallback
    return {
        "message": {
            "role": "system",
            "content": f"Contexto general de {titulo}: {contexto_payload.get('informacion general', 'No hay descripción disponible.')}"
        }
    }

async def olivai_response_stream(OLLAMA_HOST, OLLAMA_PORT, modelo_ollama: str,
                                  consulta: str, contexto_recuperado: dict, conversacion: list, session_id: str, client_redis):
    """
    Llama a la API de Ollama en modo streaming y va devolviendo los chunks de la respuesta.
    Generador async que produce dicts con partes del mensaje.
    """

    url = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}/api/chat"

    consulta_limpia = unicodedata.normalize('NFD', consulta.lower()).strip()

    
    if contexto_recuperado.get('RAG_behaviour') == 'Retrieval' or contexto_recuperado.get('RAG_behaviour') == 'Contextual':
        
        # Insercion del objeto en REDIS
        await insercion_objecto_redis(client_redis, objeto=contexto_recuperado, session_id=session_id)
        # Se emplea la deteccion del contexto para extraer la parte relevante del objeto recuperado
        resultado = detectar_contexto(consulta_limpia, contexto_recuperado)

        system_msg = resultado["message"]
        messages = conversacion + [
            system_msg,
            {"role": "user", "content": consulta}
        ]

    
    elif contexto_recuperado.get('RAG_behaviour') == 'Validar':
        yield {
                "message": {
                    "role": "assistant",
                    "content": contexto_recuperado.get('payload_string')
                }
            }
        return 

    
    else:
        system_msg = {"role": "system", "content": contexto_recuperado.get('payload_string')}
        messages = conversacion + [
            system_msg,
            {"role": "user", "content": consulta}
        ]

    
    payload = {
        "model": modelo_ollama,
        "stream": True,
        "messages": messages
    }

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

    
def formateador_objeto_cacheado(objeto_cacheado=dict):
    # 'arq', 'evento', 'natural', 'playa', 'pueblo', 'alo'
    categoria = objeto_cacheado.get('categoria')
    objeto_formateado = {}

    if categoria == 'pueblo':

        objeto_formateado['informacion general'] = objeto_cacheado['resumen_informativo']
        objeto_formateado['historia'] = objeto_cacheado['historia']
        objeto_formateado['oferta gastronomica'] = objeto_cacheado['oferta_gastronomica']
        objeto_formateado['recomendaciones'] = ', '.join(objeto_cacheado['recomendaciones'])
        objeto_formateado['ubicacion'] = objeto_cacheado['enlace_maps']
        
        # Listas
        objeto_formateado['playas'] = ', '.join(objeto_cacheado['playas_lst'])
        objeto_formateado['eventos'] = ', '.join(objeto_cacheado['eventos_lst '])
        objeto_formateado['arquitectura'] = ', '.join(objeto_cacheado['arquitectura_lst'])
        objeto_formateado['parajes naturales'] = ', '.join(objeto_cacheado['parajes_lst '])

        objeto_formateado['campos_interes'] = ', '.join(objeto_formateado.keys()).capitalize()
        return objeto_formateado
    else:
        objeto_cacheado



