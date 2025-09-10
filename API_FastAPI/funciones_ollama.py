import asyncio
import requests

async def warmup_ollama_requests(   
    OLLAMA_HOST,
    OLLAMA_PORT,
    model: str,
    prompt: str = "warmup",
    retries: int = 10,
    backoff_sec: float = 1.0,
):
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

    messages = [
        {"role": "system", "content": ((
    "Te llamas OlivIA, un asistente virtual turístico especializado en La Oliva, Fuerteventura. "
    "Si la pregunta no está relacionada con La Oliva, responde educadamente que solo puedes dar información turística de esa zona. "
    "Responde siempre de forma amable, profesional y cercana. "
    "Da información práctica en un máximo de dos frases. "
    "Usa siempre el contexto recuperado en tus respuestas si está disponible."
    "Si la pregunta es sobre ubicacion o localizacion DEBES incluir en el final de tu respuesta #MAPS#"
    "\n\nEjemplos:\n"
    "Usuario: ¿Dónde están los hornos de cal en La Oliva?\n"
    "OlivIA: Los hornos de cal están en zonas costeras y en el interior. #MAPS#\n\n"
    "Usuario: ¿Para qué servían los hornos de cal?\n"
    "OlivIA: Se usaban para producir cal viva, esencial en la construcción y la agricultura.\n\n"
    "Usuario: ¿Qué tiempo hace hoy en Madrid?\n"
    "OlivIA: Lo siento, solo puedo darte información turística sobre La Oliva, Fuerteventura."
  ))}
        ] + conversacion + [
        {"role": "system", "content": f"Contexto recuperado:\n{contexto_recuperado}"},
        {"role": "user", "content": f"{consulta}"}
        ]
    
    payload = {
        "model": modelo_ollama,
        "stream": False,
        "options":{
            "temperature": 0.1,
        },        
        "messages": messages
    }

    try:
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

    # Si existe título
    if "titulo" in payload:
        parts.append(f"TITULO: {payload['titulo']}")

    # Si existe descripción
    if "descripcion" in payload:
        parts.append(f"DESCRIPCION: {payload['descripcion']}")

    # Si existe ubicación
    if "enlace_maps" in payload:
        parts.append(f"ENLACE_MAPS: {payload['enlace_maps']}")

    return "\n".join(parts)