import json
import asyncio

async def insercion_modicificacion_redis(client_redis,session_id,consulta_formateada, respuesta):

    # Se guarda la consulta, sea nueva o parte de una conversacion existente                                    
    await client_redis.rpush(f"session:{session_id}:chat", json.dumps(consulta_formateada))
    # Guardado de la respuesta del modelo
    await client_redis.rpush(f"session:{session_id}:chat", json.dumps(respuesta["message"]))
    # Limitacion a 15 ultimos mensajes
    await client_redis.ltrim(f"session:{session_id}:chat", -15, -1)
    # Expira en 15 minutos, pero cada vez que el usuario escriba de nuevo se resetea.
    await client_redis.expire(f"session:{session_id}:chat", 900)  