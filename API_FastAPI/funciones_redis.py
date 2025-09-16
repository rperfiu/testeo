import json
from typing import Any, Dict


async def insercion_modicificacion_redis(
    client_redis,
    session_id: str,
    consulta_formateada: Dict[str, Any],
    respuesta: Dict[str, Any],
) -> None:
    """Inserta el turno user/assistant en Redis y mantiene una ventana reciente.

    - Lista en `session:{session_id}:chat` con elementos JSON serializados.
    - Guarda el mensaje del usuario y la respuesta del asistente.
    - Recorta a los últimos 15 elementos y renueva expiración.
    """

    key = f"session:{session_id}:chat"

    # Guardar turno del usuario
    await client_redis.rpush(key, json.dumps(consulta_formateada))
    # Guardar turno del asistente (estructura devuelta por Ollama en respuesta["message"]) 
    await client_redis.rpush(key, json.dumps(respuesta["message"]))

    # Ventana deslizante: últimos 15 elementos (7 pares + 1). Ajustable según necesidad
    await client_redis.ltrim(key, -15, -1)

    # TTL: 15 minutos (se renueva en cada interacción)
    await client_redis.expire(key, 900)
