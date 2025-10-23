import json
from typing import Any, Dict
import time

from API_FastAPI.funciones_datos import bool_to_str, lista_bullet_points


async def insercion_conversacion_redis(client_redis,session_id: str,consulta_formateada: Dict[str, Any],respuesta: Dict[str, Any]) -> None:
    """Inserta el turno user/assistant en Redis y mantiene una ventana reciente.

    - Lista en `session:{session_id}:chat` con elementos JSON serializados.
    - Guarda el mensaje del usuario y la respuesta del asistente.
    - Recorta a los últimos 15 elementos y renueva expiración.
    """

    # Deprecated

    try:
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
    except Exception as e:
        raise Exception(f"Error insercion conversacion redis: {e}")

async def insercion_objecto_redis(client_redis, objeto, session_id: str, ttl: int = None):
    """
    Inserta el objeto completo en Redis solo si no existe.
    Si ya existe, solo renueva el TTL.
    """
    key = f"session:{session_id}:context"

    # Si viene en bytes o JSON string, decodifica
    if isinstance(objeto, (bytes, bytearray)):
        objeto = json.loads(objeto.decode("utf-8"))

    # 🔍 Comprobamos si ya existe un contexto cacheado
    existe = await client_redis.exists(key)

    if existe:
        # Solo refresca el TTL si ya existe
        await client_redis.expire(key, ttl)
        print(f"🔁 Contexto ya existente, TTL renovado para {key}")
        

    # ✅ Inserción segura (solo si no existía)
    objeto["timestamp"] = time.time()
    await client_redis.set(key, json.dumps(objeto, ensure_ascii=False))
    print(f"💾 Nuevo contexto insertado en Redis para {key}")

async def recuperar_objeto_redis(client_redis, session_id: str):
    """
    Recupera un objeto cacheado en Redis y lo devuelve como dict.
    Si el objeto ha superado el tiempo máximo de retención, devuelve None.
    """
    tiempo_retencion_max = 250  # segundos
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

        # --- Validar timestamp ---
        timestamp = data.get("timestamp", 0)
        tiempo_transcurrido = time.time() - timestamp

        if tiempo_transcurrido > tiempo_retencion_max:
            print(f"Tiempo de retención superado ({tiempo_transcurrido:.1f}s) → expirado.")
            return None

        return data

    except json.JSONDecodeError as e:
        raise Exception(f"[Redis] Error decodificando JSON: {e}")
    except Exception as e:
        raise Exception(f"[Redis] Error recuperando objeto: {e}")

async def guardar_bloque_conversacion(client_redis, session_id: str, consulta: str, respuesta_texto: str):
    """
    Inserta en Redis un turno completo: mensaje del usuario y respuesta del asistente.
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

        # Mantener solo los últimos 15 elementos
        # await client_redis.ltrim(key, -15, -1)

        # TTL --- De momento nos interesa guardar las conversacion posible analisis en el futuro
        # await client_redis.expire(key, 900)

        print(f"💾 Conversación guardada correctamente en {key}")

    except Exception as e:
        print(f"❌ Error guardando bloque de conversación: {e}")

async def borrar_objeto_redis(client_redis, session_id: str):
    """Elimina el contexto cacheado de una sesión específica."""
    key = f"session:{session_id}:context"
    borrado = await client_redis.delete(key)
    if borrado:
        print(f"🗑️ Contexto eliminado: {key}")
    else:
        print(f"⚠️ No existía contexto para: {key}")

def formateador_objeto_cacheado(objeto_cacheado: dict):
    """
    Formatea un objeto cacheado de Redis según su categoría.
    Devuelve un diccionario con todos los campos relevantes y una lista 'campos_interes'.
    """

    try:
        categoria = (objeto_cacheado.get("categoria") or "").lower().strip()
        objeto_formateado = {}

        # --- Comunes a todas las categorías ---
        objeto_formateado["titulo"] = objeto_cacheado.get("titulo")
        objeto_formateado["informacion general"] = objeto_cacheado.get("resumen_informativo")
        objeto_formateado["historia"] = objeto_cacheado.get("historia")
        objeto_formateado["ubicacion"] = objeto_cacheado.get("enlace_maps")
        objeto_formateado["categoria"] = categoria


        # --- Por categoría ---
        if categoria == "pueblo":
            objeto_formateado["oferta gastronomica"] = objeto_cacheado.get("oferta_gastronomica")
            objeto_formateado["recomendaciones"] = (f'### ✨ Principales recomendaciones de {objeto_formateado["titulo"]}:\n\n{lista_bullet_points(objeto_cacheado.get("recomendaciones").split(";"))}\n\n')
            
            # Listas asociadas
            objeto_formateado["playas"] = (f'### 🏝️ Playas destacadas de {objeto_formateado["titulo"]}:\n\n{lista_bullet_points(objeto_cacheado.get("playas_lst"))}\n\n')
            objeto_formateado["eventos"] = (f'### 🎉 Eventos destacados de {objeto_formateado["titulo"]}:\n\n{lista_bullet_points(objeto_cacheado.get("eventos_lst"))}\n\n')
            objeto_formateado["arquitectura"] = (f'### 🎉 Arquitectura destacada de {objeto_formateado["titulo"]}:\n\n{lista_bullet_points(objeto_cacheado.get("arquitectura_lst"))}\n\n')
            objeto_formateado["parajes naturales"] = (f'### 🌄 Parajes naturales destacados de {objeto_formateado["titulo"]}:\n\n{lista_bullet_points(objeto_cacheado.get("parajes_lst"))}\n\n')

            # Agregacion alojamientos
            objeto_formateado["informacion turistica"] = objeto_cacheado.get("informacion_turistica")


        elif categoria == "playa":
            objeto_formateado["duchas"] = f'{objeto_formateado["titulo"]} {objeto_cacheado.get("duchas")} tiene duchas.'
            objeto_formateado["restauracion en la playa"] = f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("restauracion_en_la_playa"))} tiene restauracion en la playa.'
            objeto_formateado["accesible minusvalidos"] = f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("accesible_minusvalidos"))} tiene acceso para minusvalidos.'
            objeto_formateado["playa piedra"] = f'{objeto_formateado["titulo"]} {objeto_cacheado.get("accesible_minusvalidos")} es un playa de piedra.'
            # Pendiente de entender la peligrosidad
            objeto_formateado["peligrosidad playa"] = objeto_cacheado.get("peligrosidad_playa")
            objeto_formateado["parking"] = f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("parking"))} tiene parking. {objeto_cacheado.get("descripcion_parking")}'

        elif categoria == "evento":
            objeto_formateado["precio entrada"] = f'El precio de entrada es {objeto_cacheado.get("precio_entrada")}'
            objeto_formateado["mes"] = f'El evento tiene lugar en {objeto_cacheado.get("mes")}'
            objeto_formateado["web"] = f'Puede acceder a la web en el siguiente enlace: {objeto_cacheado.get("web")}'
            objeto_formateado["parking"] = f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("parking"))} tiene parking. {objeto_cacheado.get("descripcion_parking")}'

        elif categoria == "arq":
            objeto_formateado["precio entrada"] = f'El precio de entrada es {objeto_cacheado.get("precio_entrada")}'
            objeto_formateado["horario"] = objeto_cacheado.get("horario")
            objeto_formateado["parking"] = f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("parking"))} tiene parking. {objeto_cacheado.get("descripcion_parking")}'

        elif categoria == "natural":
            objeto_formateado["origen geologico"] = objeto_cacheado.get("origen_geologico")
            objeto_formateado["restauracion dentro del paraje"] = f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("restauracion_dentro_del_paraje"))} tiene restauracion dentro del paraje natural.'
            objeto_formateado["oficina de informacion"] = f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("oficina_de_informacion"))} tiene oficina de informacion.'
            objeto_formateado["parking"] = f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("parking"))} tiene parking. {objeto_cacheado.get("descripcion_parking")}'

        elif categoria == "municipio":
            objeto_formateado["oferta gastronomica"] = objeto_cacheado.get("oferta_gastronomica")
            objeto_formateado["recomendaciones"] = objeto_cacheado.get("recomendaciones")

        # --- Generar campos_interes ---
        campos_interes = [k for k, v in objeto_formateado.items() if v not in (None, "", [], {})]
        campos_interes = [campo for campo in campos_interes if campo not in ['titulo', 'categoria']]
        objeto_formateado["campos_interes"] = campos_interes

        return objeto_formateado

    except Exception as e:
        raise Exception(f"Error formateando objeto cacheado: {e}")

