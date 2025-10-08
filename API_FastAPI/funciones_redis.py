import json
from typing import Any, Dict
import time


async def insercion_conversacion_redis(client_redis,session_id: str,consulta_formateada: Dict[str, Any],respuesta: Dict[str, Any]) -> None:
    """Inserta el turno user/assistant en Redis y mantiene una ventana reciente.

    - Lista en `session:{session_id}:chat` con elementos JSON serializados.
    - Guarda el mensaje del usuario y la respuesta del asistente.
    - Recorta a los últimos 15 elementos y renueva expiración.
    """

    key = f"session:{session_id}:chat"

    # La estructura de datos empleada para almacenar la conversacion es un array en redis.

    # Guardar turno del usuario
    await client_redis.rpush(key, json.dumps(consulta_formateada))
    # Guardar turno del asistente (estructura devuelta por Ollama en respuesta["message"]) 
    await client_redis.rpush(key, json.dumps(respuesta["message"]))

    # Ventana deslizante: últimos 15 elementos (7 pares + 1). Ajustable según necesidad
    await client_redis.ltrim(key, -15, -1)

    # TTL: 15 minutos (se renueva en cada interacción)
    await client_redis.expire(key, 900)

async def insercion_objecto_redis(client_redis, objeto: dict, session_id: str):
    key = f"session:{session_id}:context"
    # Borras cualquier valor previo (puede ser hash de antes)
    await client_redis.delete(key)
    
    objeto['timestamp'] = time.time()  # Evitas problemas de serializacion con datetime
    # Guardas el objeto como JSON string
    await client_redis.set(key, json.dumps(objeto, ensure_ascii=True))

    # TTL: 1 minuto (se renueva en cada interacción)
    await client_redis.expire(key, 60)

async def recuperar_objeto_redis(client_redis, session_id: str):

    tiempo_retencion_max = 70 # Segundos
    key = f"session:{session_id}:context"
    raw = await client_redis.get(key)
    if raw:
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")

        data = json.loads(raw)
        timestamp = data.get("timestamp", 0)
        
        if time.time() - timestamp > tiempo_retencion_max:
            print(f'Tiempo de retencion superado: {time.time() - timestamp} segundos')
            return None
        
        return data
    
    return None


