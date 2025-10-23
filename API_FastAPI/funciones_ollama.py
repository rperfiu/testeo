import asyncio
import unicodedata
import requests
import httpx
import json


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

def extraccion_campo_objeto_cacheado(consulta: str, contexto: dict):
    """
    Extrae directamente un campo del objeto cacheado según la palabra clave
    que el usuario haya introducido (ej. 'historia', 'playas', 'ubicacion', etc.)
    """
    try:
        def normalizar(texto):
            texto = unicodedata.normalize("NFD", texto)
            texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")  # elimina acentos
            return texto.lower().strip()

        consulta_norm = normalizar(consulta)
        categoria = (contexto.get("categoria") or "").lower().strip()

        # === CAMPOS SEGÚN CATEGORÍA ===
        if categoria == "pueblo":
            palabras_clave_dict = {
                "informacion general": contexto.get("informacion general"),
                "historia": contexto.get("historia"),
                "oferta gastronomica": contexto.get("oferta gastronomica"),
                "recomendaciones": contexto.get("recomendaciones"),
                "ubicacion": contexto.get("ubicacion"),
                "playas": contexto.get("playas"),
                "eventos": contexto.get("eventos"),
                "arquitectura": contexto.get("arquitectura"),
                "parajes naturales": contexto.get("parajes naturales"),
                "informacion turistica": contexto.get("informacion turistica"),              
            }

        elif categoria == "playa":
            palabras_clave_dict = {
                "informacion general": contexto.get("informacion general"),
                
                "duchas": contexto.get("duchas"),
                "restauracion en la playa": contexto.get("restauracion en la playa"),
                "accesible minusvalidos": contexto.get("accesible minusvalidos"),
                "peligrosidad playa": contexto.get("peligrosidad playa"),
                "parking": contexto.get("parking"),
                "ubicacion": contexto.get("ubicacion"),
            }

        elif categoria == "evento":
            palabras_clave_dict = {
                "informacion general": contexto.get("informacion general"),
                "historia": contexto.get("historia"),
                "precio entrada": contexto.get("precio entrada"),
                "mes": contexto.get("mes"),
                "web": contexto.get("web"),
                "ubicacion": contexto.get("ubicacion"),
            }

        elif categoria == "arq":
            palabras_clave_dict = {
                "informacion general": contexto.get("informacion general"),
                "historia": contexto.get("historia"),
                "precio entrada": contexto.get("precio entrada"),
                "horario apertura": contexto.get("horario apertura"),
                "horario cierre": contexto.get("horario cierre"),
                "parking": contexto.get("parking"),
                "ubicacion": contexto.get("ubicacion"),
            }

        elif categoria == "natural":
            palabras_clave_dict = {
                "informacion general": contexto.get("informacion general"),
                "origen geologico": contexto.get("origen geologico"),
                "restauracion dentro del paraje": contexto.get("restauracion dentro del paraje"),
                "oficina de informacion": contexto.get("oficina de informacion"),
                "parking": contexto.get("parking"),
                "ubicacion": contexto.get("ubicacion"),
            }

        elif categoria == "municipio":

            palabras_clave_dict = {
                "informacion general": contexto.get("informacion general"),
                "historia": contexto.get("historia"),
                "oferta gastronomica": contexto.get("oferta gastronomica"),
                "recomendaciones": contexto.get("recomendaciones"),
                "ubicacion": contexto.get("ubicacion"),
            }

        else:
            # Si no se reconoce la categoría, usamos un conjunto básico
            palabras_clave_dict = {
                "informacion general": contexto.get("informacion general"),
                "historia": contexto.get("historia"),
                "ubicacion": contexto.get("ubicacion"),
            }

        # === DETECCIÓN DE LA PALABRA CLAVE ===
        palabra_detectada = next(
            (clave for clave in palabras_clave_dict.keys() if clave in consulta_norm),
            None
        )

        if palabra_detectada:
            contenido_campo = palabras_clave_dict.get(palabra_detectada)

            if not contenido_campo:
                print(f"⚠️ Campo '{palabra_detectada}' está vacío en el objeto cacheado.")
                return "NO_HAY_CONTENIDO"


            print(f"✅ Campo '{palabra_detectada}' detectado en la categoria del objeto cacheado ({categoria}).")
            return {
                "role": "system",
                "content": contenido_campo
            }

        # --- Si no coincide directamente ---
        print(f"❌ No se encontró coincidencia para '{consulta_norm}' en la categoría '{categoria}'.")
        
        return "NO_HAY_PALABRA_CLAVE"

    except Exception as e:
        raise Exception(f"Error en la extracción del campo objeto cacheado: {e}")
                
async def olivai_response_stream(OLLAMA_HOST, OLLAMA_PORT, modelo_ollama: str,
                                  consulta: str, conversacion: list, system_msg):
    """
    Llama a la API de Ollama en modo streaming y va devolviendo los chunks de la respuesta.
    Generador async que produce dicts con partes del mensaje.
    """

    url = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}/api/chat"

    # 🧹 Limpieza previa de los mensajes (para evitar estructuras anidadas)
    mensajes_limpios = []
    for msg in conversacion or []:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        # Aplanar si el contenido viene como dict (por ejemplo {"role": "system", "content": "..."} )
        if isinstance(content, dict):
            content = content.get("content", "")
        mensajes_limpios.append({"role": role, "content": str(content)})

    # 🧩 Añadir el mensaje de sistema y la consulta actual
    messages = mensajes_limpios + [
        system_msg,
        {"role": "user", "content": consulta}
    ]

    payload = {
        "model": modelo_ollama,
        "stream": True,
        "messages": messages
    }

    print(f"🧾 PAYLOAD ENVIADO A OLLAMA: {payload}")

    try:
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

    except httpx.RequestError as e:
        yield {"error": f"Error de conexión con Ollama: {e}"}







