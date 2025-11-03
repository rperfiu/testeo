import json
from typing import Any, Dict
import time

from fastapi.responses import JSONResponse

from API_FastAPI.funciones_datos import formateo_objeto_cacheado_ale, formateo_objeto_cacheado_esp, formateo_objeto_cacheado_fra, formateo_objeto_cacheado_ing, limpiar_json_profundo


async def insercion_objecto_redis(client_redis, objeto, session_id: str, idioma:str,  ttl: int = None):
    """
    Inserta un objeto de contexto completo en Redis asociado a una sesión específica e 
    incluye el idioma del contexto para su identificación posterior.  
    Si el objeto ya existe, **solo se renueva su TTL (tiempo de vida)** sin sobrescribirlo.

    Esta función se utiliza para almacenar en caché información contextual relevante
    del flujo RAG o de una conversación (por ejemplo, una entidad turística o un 
    resultado previo de recuperación).  
    El objeto se guarda en formato JSON bajo la clave:

    ``session:{session_id}:context``

    Antes de la inserción:
      - Se limpia el objeto con :func:`limpiar_json_profundo` para garantizar su 
        serialización JSON correcta.  
      - Se añade el campo ``idioma`` al objeto, indicando el idioma activo en la sesión.

    :param client_redis:
        Cliente asíncrono de Redis utilizado para realizar la operación de inserción.  
        Debe ser una instancia de :class:`redis.asyncio.Redis` o compatible.
    :type client_redis: redis.asyncio.Redis

    :param objeto:
        Objeto de contexto a almacenar en Redis.  
        Puede ser un diccionario o una cadena JSON.  
        Si se proporciona en bytes, se decodifica automáticamente.  
        El objeto se ampliará con las claves ``idioma`` y ``timestamp`` antes de almacenarse.
    :type objeto: dict | str | bytes

    :param session_id:
        Identificador único de la sesión actual.  
        Se usa para construir la clave Redis ``session:{session_id}:context``.
    :type session_id: str

    :param idioma:
        Idioma del contexto a almacenar.  
        Se inserta dentro del objeto cacheado bajo la clave ``idioma`` para facilitar 
        su identificación y recuperación posterior.  
        Generalmente validado con :func:`validador_idioma`.  
        Ejemplos: ``'esp'``, ``'ing'``, ``'fra'``, ``'ale'``.
    :type idioma: str

    :param ttl:
        Tiempo de vida (en segundos) para el objeto almacenado.  
        Si se especifica, el TTL se renueva en cada inserción o actualización.
    :type ttl: int, optional

    :raises Exception:
        Si ocurre un error durante la serialización, inserción o comunicación con Redis.

    :returns:
        No devuelve ningún valor.  
        Inserta o actualiza el contexto en Redis, garantizando persistencia temporal 
        y registro del idioma.
    :rtype: None

    :example:

        >>> contexto = {
        ...     "categoria": "pueblo",
        ...     "titulo": "Corralejo",
        ...     "historia": "Antiguo puerto pesquero convertido en zona turística.",
        ... }
        >>> await insercion_objecto_redis(
        ...     client_redis=redis_client,
        ...     objeto=contexto,
        ...     session_id="user_123",
        ...     idioma="esp",
        ...     ttl=900
        ... )
        💾 Nuevo contexto insertado en Redis para session:user_123:context

        >>> # Segunda inserción del mismo contexto solo renueva el TTL
        >>> await insercion_objecto_redis(redis_client, contexto, "user_123", idioma="esp", ttl=900)
        🔁 Contexto ya existente, TTL renovado para session:user_123:context
    """
    
    key = f"session:{session_id}:context"

    # Limpiar objeto antes de guardar para poder resolver problemas de serializacion JSON
    try:
        objeto = limpiar_json_profundo(objeto)
    except Exception as e:
                return JSONResponse(status_code=400, content={"error insercion objeto": f"Error en limpiar Json Profundo --{e}"})
    objeto['idioma'] = idioma

    # Si viene en bytes o JSON string, decodifica
    if isinstance(objeto, (bytes, bytearray)):
        objeto = json.loads(objeto.decode("utf-8"))

    # 🔍 Comprobamos si ya existe un contexto cacheado
    try:
        existe = await client_redis.exists(key)
    except Exception as e:
                return JSONResponse(status_code=400, content={"error insercion objeto": f"Error en existe --{e}"})

    if existe:
        # Solo refresca el TTL si ya existe
        await client_redis.expire(key, ttl)
        print(f"🔁 Contexto ya existente, TTL renovado para {key}")
    try:
        await client_redis.set(key, json.dumps(objeto, ensure_ascii=False))
    except Exception as e:
                return JSONResponse(status_code=400, content={"error insercion objeto": f"Error en insertar el objeto en REDIS --{e}"})
    print(f"💾 Nuevo contexto insertado en Redis para {key}")

async def recuperar_objeto_redis(client_redis, session_id: str):
    
    """
    Recupera un objeto de contexto previamente almacenado en Redis y lo devuelve 
    como un diccionario de Python.

    La función accede a la clave ``session:{session_id}:context`` para obtener el 
    contexto asociado a la sesión actual.  
    Si no existe o ha expirado, devuelve ``None``.

    El contenido almacenado se deserializa desde JSON y se normaliza a ``dict``.  
    Se gestionan correctamente tanto valores en formato *bytes* como cadenas.

    :param client_redis:
        Cliente asíncrono de Redis utilizado para la operación de lectura.  
        Debe ser una instancia de :class:`redis.asyncio.Redis` o compatible.
    :type client_redis: redis.asyncio.Redis

    :param session_id:
        Identificador único de la sesión de usuario.  
        Se utiliza para construir la clave Redis ``session:{session_id}:context``.
    :type session_id: str

    :raises Exception:
        - Si ocurre un error durante la comunicación con Redis.  
        - Si el contenido no puede deserializarse correctamente desde JSON.

    :returns:
        El objeto de contexto almacenado en Redis, convertido a ``dict``.  
        Si la clave no existe o ha expirado, devuelve ``None``.
    :rtype: dict | None

    :example:

        >>> # Recuperar el contexto almacenado para una sesión activa
        >>> contexto = await recuperar_objeto_redis(client_redis=redis_client, session_id="user_123")
        >>> if contexto:
        ...     print("✅ Contexto recuperado:", contexto["categoria"])
        ... else:
        ...     print("⚠️ No se encontró contexto cacheado.")

        ✅ Contexto recuperado: pueblo
    """

    key = f"session:{session_id}:context"

    try:
        raw = await client_redis.get(key)
        if not raw:
            return None

        # --- Deserializar si es bytes ---
        if isinstance(raw, (bytes, bytearray)):
            raw = raw.decode("utf-8")

        # --- Convertir a JSON ---
        data = json.loads(raw)

        return data

    except json.JSONDecodeError as e:
        raise Exception(f"[Redis] Error decodificando JSON: {e}")
    except Exception as e:
        raise Exception(f"[Redis] Error recuperando objeto: {e}")

async def guardar_bloque_conversacion(client_redis, session_id: str, consulta: str, respuesta_texto: str):
    
    """
    Guarda un bloque completo de conversación (consulta del usuario + respuesta del asistente)
    en Redis bajo la sesión activa.

    Cada turno se almacena como dos elementos JSON serializados dentro de la lista:

    ``session:{session_id}:chat``

    - El primer elemento representa el mensaje del **usuario** (``role='user'``).  
    - El segundo, la **respuesta del asistente** (``role='assistant'``).  
    - Se conserva únicamente una **ventana deslizante de los últimos 3 elementos**,
      garantizando así un historial breve y relevante.

    :param client_redis:
        Cliente asíncrono de Redis utilizado para almacenar el bloque de conversación.  
        Debe ser una instancia de :class:`redis.asyncio.Redis` o compatible.
    :type client_redis: redis.asyncio.Redis

    :param session_id:
        Identificador único de la sesión actual.  
        Se usa para construir la clave Redis ``session:{session_id}:chat``.
    :type session_id: str

    :param consulta:
        Texto del mensaje enviado por el usuario.  
        Se guarda como parte del historial con ``role='user'``.
    :type consulta: str

    :param respuesta_texto:
        Texto de la respuesta generada por el asistente (modelo, motor RAG, etc.).  
        Se guarda con ``role='assistant'``.
    :type respuesta_texto: str

    :raises Exception:
        Si ocurre un error durante la serialización, inserción o comunicación con Redis.

    :returns:
        No devuelve ningún valor.  
        Inserta el turno de conversación en Redis y mantiene el historial limitado.
    :rtype: None

    :example:

        >>> await guardar_bloque_conversacion(
        ...     client_redis=redis_client,
        ...     session_id="user_123",
        ...     consulta="¿Qué eventos hay en La Oliva este mes?",
        ...     respuesta_texto="En octubre se celebra la Feria de Artesanía y el Festival de Música Canaria."
        ... )
        💾 Conversación guardada correctamente en session:user_123:chat
    """
    
    try:
        key = f"session:{session_id}:chat"

        consulta_formateada = {"role": "user", "content": consulta}
        respuesta_formateada = {
            "message": {
                "role": "assistant",
                "content": respuesta_texto
            }
        }

        # Guardar turno del usuario
        await client_redis.rpush(key, json.dumps(consulta_formateada))
        # Guardar turno del asistente
        await client_redis.rpush(key, json.dumps(respuesta_formateada["message"]))

        # Mantener solo los últimos 3 elementos
        await client_redis.ltrim(key, -3, -1)

        print(f"💾 Conversación guardada correctamente en {key}")

    except Exception as e:
        print(f"❌ Error guardando bloque de conversación: {e}")

async def borrar_objeto_redis(client_redis, session_id: str):
    
    """
    Elimina el objeto de contexto cacheado asociado a una sesión específica en Redis.

    La función elimina la clave:
    ``session:{session_id}:context``  
    del espacio de nombres de Redis, limpiando así el contexto almacenado para esa sesión.

    Si la clave no existe, no se lanza excepción, pero se notifica mediante un mensaje
    informativo en consola.

    :param client_redis:
        Cliente asíncrono de Redis utilizado para la operación de eliminación.  
        Debe ser una instancia de :class:`redis.asyncio.Redis` o compatible.
    :type client_redis: redis.asyncio.Redis

    :param session_id:
        Identificador único de la sesión cuyo contexto debe eliminarse.  
        Se usa para construir la clave Redis ``session:{session_id}:context``.
    :type session_id: str

    :raises Exception:
        Si ocurre un error durante la comunicación con Redis.

    :returns:
        No devuelve ningún valor.  
        Imprime un mensaje indicando si el contexto fue eliminado o no existía.
    :rtype: None

    :example:

        >>> await borrar_objeto_redis(client_redis=redis_client, session_id="user_123")
        🗑️ Contexto eliminado: session:user_123:context

        >>> await borrar_objeto_redis(client_redis=redis_client, session_id="user_999")
        ⚠️ No existía contexto para: session:user_999:context
    """

    key = f"session:{session_id}:context"

    borrado = await client_redis.delete(key)

    if borrado:
        print(f"🗑️ Contexto eliminado: {key}")
    else:
        print(f"⚠️ No existía contexto para: {key}")

def formateador_objeto_cacheado(objeto_cacheado: dict, idioma:str):
    
    """
    Formatea un objeto cacheado proveniente de Redis según su categoría e idioma.

    Esta función actúa como un **router central de formateo**: detecta el idioma y la categoría
    del objeto cacheado y delega el procesamiento a la función de formateo correspondiente
    (`formateo_objeto_cacheado_esp`, `formateo_objeto_cacheado_ing`, `formateo_objeto_cacheado_fra`,
    o `formateo_objeto_cacheado_ale`).

    Cada función específica de idioma se encarga de:
        - Traducir las claves y textos según el idioma indicado.
        - Estructurar el contenido relevante por categoría.
        - Generar una lista de campos útiles para el frontend (`campos_interes`).

    :param objeto_cacheado:
        Diccionario obtenido del almacenamiento en caché (por ejemplo, Redis o Qdrant),
        que contiene los datos de una entidad turística junto con su idioma y categoría.

        Debe incluir al menos:
        - `idioma`: código ISO reducido del idioma (`'esp'`, `'ing'`, `'fra'`, `'ale'`).
        - `categoria`: tipo de entidad (`'pueblo'`, `'playa'`, `'evento'`, `'arq'`, `'natural'`, `'municipio'`).

    :type objeto_cacheado: dict

    :returns:
        Un diccionario estructurado y adaptado al idioma correspondiente, con todos los campos
        relevantes para el frontend y la lista `campos_interes` que indica los elementos de interés.

        Ejemplo de salida:
        .. code-block:: python

            {
                "titulo": "Corralejo",
                "historia": "Antiguo puerto pesquero convertido en zona turística.",
                "playas": "### 🏝️ Playas destacadas de Corralejo:\n- Grandes Playas\n- Playa del Médano",
                "categoria": "pueblo",
                "campos_interes": ["historia", "playas", "recomendaciones"]
            }

    :rtype: dict

    :raises ValueError:
        Si el objeto cacheado no contiene los campos obligatorios `idioma` o `categoria`.

    :raises Exception:
        Si ocurre un error durante la detección del idioma, la categoría o el proceso
        de formateo por idioma/categoría.

    :example:

        >>> objeto = {
        ...     "idioma": "ing",
        ...     "categoria": "playa",
        ...     "titulo": "Sotavento",
        ...     "resumen_informativo": "One of the most famous beaches in Fuerteventura.",
        ...     "duchas": True,
        ...     "parking": True
        ... }
        >>> formateador_objeto_cacheado(objeto)
        {
            "title": "Sotavento",
            "general information": "One of the most famous beaches in Fuerteventura.",
            "showers": "Sotavento has showers.",
            "parking": "Sotavento has parking.",
            "campos_interes": ["general information", "showers", "parking"]
        }
    """

    try:
        idioma = objeto_cacheado.get("idioma") or idioma
        # Se valida que el idioma no sea None
        if not idioma: 
            raise ValueError("El objeto cacheado no contiene el campo 'idioma'.")
    except Exception as e:
        raise Exception(f"Error extrayendo idioma del objeto cacheado: {e}")

    try:
        categoria = objeto_cacheado.get("categoria").lower().strip()
        if not categoria:
            raise ValueError("El objeto cacheado no contiene el campo 'categoria'.")
    except Exception as e:
        raise Exception(f"Error extrayendo categoria del objeto cacheado: {e}")
    try:
        if idioma == 'esp':
            objeto_formateado = formateo_objeto_cacheado_esp(objeto_cacheado, categoria, idioma)
        elif idioma == 'ing':
            objeto_formateado = formateo_objeto_cacheado_ing(objeto_cacheado, categoria, idioma) 
        elif idioma == 'fra':
            objeto_formateado = formateo_objeto_cacheado_fra(objeto_cacheado, categoria, idioma) 
        elif idioma == 'ale':
            objeto_formateado = formateo_objeto_cacheado_ale(objeto_cacheado, categoria, idioma) 

        return objeto_formateado

    except Exception as e:
        raise Exception(f"Error formateando objeto cacheado: {e}")

