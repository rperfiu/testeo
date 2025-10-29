import asyncio
import requests
import httpx
import json


async def warmup_ollama_requests(OLLAMA_HOST, OLLAMA_PORT, model: str, prompt: str = "warmup", retries: int = 10, backoff_sec: float = 1.0):
    """
    Realiza una llamada de *warm-up* al servidor **Ollama** para mantener un modelo cargado en memoria.

    Esta función envía una petición de tipo ``/api/generate`` al servidor de Ollama, 
    con el objetivo de mantener el modelo indicado activo y evitar tiempos de arranque 
    prolongados en las primeras solicitudes.  

    Si la conexión o la solicitud fallan, la función reintenta automáticamente varias veces 
    con un retardo exponencial controlado por ``retries`` y ``backoff_sec``.

    :param OLLAMA_HOST:
        Dirección IP o nombre del host donde se ejecuta el servidor de Ollama.
        Ejemplo: ``'localhost'`` o ``'127.0.0.1'``.
    :type OLLAMA_HOST: str

    :param OLLAMA_PORT:
        Puerto del servidor Ollama (por defecto suele ser ``11434``).
    :type OLLAMA_PORT: int | str

    :param model:
        Nombre del modelo a mantener activo en Ollama.  
        Debe coincidir con uno disponible en el servidor (por ejemplo: ``'llama3'`` o ``'mistral'``).
    :type model: str

    :param prompt:
        Texto breve utilizado como *prompt* de inicialización.  
        No afecta al rendimiento, pero es requerido por el endpoint ``/api/generate``.
    :type prompt: str, optional
    :default: "warmup"

    :param retries:
        Número máximo de intentos de reconexión en caso de fallo.  
        La función intentará nuevamente hasta alcanzar este número de reintentos.
    :type retries: int, optional
    :default: 10

    :param backoff_sec:
        Tiempo (en segundos) de espera entre cada intento fallido.  
        Se puede ajustar según la latencia esperada del servidor.
    :type backoff_sec: float, optional
    :default: 1.0

    :raises Exception:
        Si después de todos los intentos el servidor Ollama no responde correctamente,
        se mostrará un mensaje de error con el detalle del último fallo.

    :returns:
        No devuelve ningún valor.  
        Si la conexión tiene éxito, imprime un mensaje de confirmación en consola:
        ``"🔥 Ollama warmup OK (intento X)"``.
    :rtype: None

    :example:

        >>> await warmup_ollama_requests(
        ...     OLLAMA_HOST="localhost",
        ...     OLLAMA_PORT=11434,
        ...     model="llama3",
        ...     prompt="init",
        ...     retries=5
        ... )
        🔥 Ollama warmup OK (intento 1)
    """

    url = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}/api/generate"

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "keep_alive": -1,     # mantener el modelo cargado indefinidamente
    }

    def _post():
        return requests.post(url, json=payload)

    last_err = None
    for attempt in range(1, retries + 1):
        try:
            resp = await asyncio.to_thread(_post)  # Ejecutar en hilo separado, para no bloquear la API
            resp.raise_for_status() # Verificar que la respuesta es un 200

            _ = resp.json() # Validacion de que la respuesta puede ser deserializada en JSON
            print(f"🔥 Ollama warmup OK (intento {attempt})")
            return
        except Exception as e:
            last_err = e
            await asyncio.sleep(backoff_sec)
    print(f"[ERROR] Warmup de Ollama falló tras {retries} intentos: {last_err}")
                
async def olivai_response_stream(OLLAMA_HOST, OLLAMA_PORT, modelo_ollama: str,
                                  consulta: str, conversacion: list, system_msg):
    """
    Envía una conversación y una nueva consulta al endpoint `/api/chat` de **Ollama** 
    y devuelve las respuestas en modo **streaming** (flujo continuo).

    Esta función actúa como generador asíncrono que produce, en tiempo real, 
    los fragmentos (*chunks*) de texto que Ollama va generando durante la inferencia.  
    Se utiliza para permitir respuestas progresivas en el frontend.

    ---
    Args:
        OLLAMA_HOST (str):
            Dirección o hostname del contenedor o servidor donde se ejecuta Ollama.
        OLLAMA_PORT (int):
            Puerto de conexión del servicio Ollama (por defecto suele ser 11434).
        modelo_ollama (str):
            Nombre del modelo registrado en Ollama (por ejemplo, `"olivIA_v2:latest"`).
        consulta (str):
            Texto actual introducido por el usuario que se enviará al modelo.
        conversacion (list):
            Lista de mensajes previos en formato [{"role": "user"/"assistant", "content": str}], 
            que representan el contexto conversacional previo.
        system_msg (dict):
            Mensaje de sistema que define el comportamiento general del modelo 
            (por ejemplo, tono, instrucciones o personalidad del asistente).

    ---
    Yields:
        dict:
            Fragmentos (*chunks*) de la respuesta generada por Ollama en formato JSON.  
            Cada fragmento contiene parte del texto producido, accesible mediante 
            `chunk["message"]["content"]`.

            Ejemplo de salida parcial:
            ```json
            {"message": {"role": "assistant", "content": "Hola, ¿cómo puedo ayudarte?"}}
            ```

    ---
    Raises:
        httpx.RequestError:
            Si ocurre un error de conexión con el servidor de Ollama.
        ValueError | JSONDecodeError:
            Si un fragmento del stream no puede parsearse correctamente como JSON.

    ---
    Nota:
        Esta función no maneja traducción ni selección de idioma.  
        Solo envía la conversación y devuelve las respuestas generadas en tiempo real 
        por el modelo configurado en Ollama.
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







