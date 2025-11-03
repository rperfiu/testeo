import os
import asyncio
import logging
import uuid
import requests
import httpx
import redis.asyncio as aioredis
import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from contextlib import asynccontextmanager
from fastapi.responses import StreamingResponse

from API_FastAPI.funciones_RAG import orquestador_RAG, extraccion_campo_objeto_cacheado
from API_FastAPI.funciones_datos import excel_to_geojson, ficha_municipio_la_oliva, limpiar_signos, logging_consultas
from API_FastAPI.funciones_elasticsearch import insercion_datos_ElasticS, insercion_ficha_la_oliva_Elastic
from API_FastAPI.funciones_ollama import olivai_response_stream, warmup_ollama_requests
from API_FastAPI.funciones_qdrant import  insercion_ficha_la_oliva_Qdrant, insert_qdrant_data
from API_FastAPI.funciones_redis import borrar_objeto_redis,  guardar_bloque_conversacion, insercion_objecto_redis

from fastapi.middleware.cors import CORSMiddleware

from fastembed import TextEmbedding

from qdrant_client import QdrantClient, models

from elasticsearch import AsyncElasticsearch


# Variables de entorno para facilitar la comunicacion entre contenedores (Declarados en el docker-compose.yaml)
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "ollama")
OLLAMA_PORT = int(os.getenv("OLLAMA_PORT"))

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT"))

QDRANT_HOST = os.getenv("QDRANT_HOST", "qdrant")
QDRANT_PORT = int(os.getenv("QDRANT_PORT"))

ES_HOST = os.getenv("ELASTICSEARCH_HOST", "elasticsearch")
ES_PORT = int(os.getenv("ELASTICSEARCH_PORT"))

# Cliente Qdrant
QDRANT_client = QdrantClient(url="http://qdrant:6333")
# Cliente Elastic Search
ELASTIC_client = AsyncElasticsearch("http://elasticsearch:9200")
# Cliente redis
r = aioredis.Redis(host= REDIS_HOST, port= REDIS_PORT, db=0)

# Modelo embedder usado
encoder_name = "sentence-transformers/all-MiniLM-L6-v2"
dense_embedding_model = TextEmbedding(model_name=encoder_name)

# Modelo usado
modelo_ollama = "olivIA_v2:latest"

# Idiomas del validos
idiomas_lst = ['esp', 'ing', 'ale', 'fra']

# Insercion de datos del excel al geojson para enriquecimiento de este mediante idiomas.   
geojson_data = excel_to_geojson('/app/datos/Datos_Chatbot_La_Oliva.xlsx','/app/datos/inventario_web.geojson')

# Iniciar los modelos al arrancar la API
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        # Esto dispara la descarga si no están en cache
        encoder_name = "sentence-transformers/all-MiniLM-L6-v2"
        dense_embedding_model = TextEmbedding(model_name=encoder_name)
        # Fuerzo la ejecucion del modelo a modo de validacion.
        _ = list(dense_embedding_model.embed("warmup"))[0]
        print("✅ Modelos precargados en el startup de FastAPI")

    except Exception as e:
        print(f'Error en la inicializacion de los modelos : {e}')

    # --- warmup de Ollama con keep_alive indefinido ---
    print('🔥 Arrancando Ollama')
    await warmup_ollama_requests(OLLAMA_HOST=OLLAMA_HOST,
                                 OLLAMA_PORT=OLLAMA_PORT,
                                 model=modelo_ollama)

    for idioma in idiomas_lst:
        # Seleccion de los datos en funcion del idioma
        geojson_idioma = geojson_data[idioma]

        # --- Insercion de datos en Qdrant a partir del geo_json por idioma ---
        print(f'📥 Insertando datos en Qdrant ({idioma})')
        await insert_qdrant_data(QDRANT_client, dense_embedding_model, geojson_idioma, idioma)
        
        print(f'📥 Insertando datos en Elastic Search ({idioma})')
        await insercion_datos_ElasticS(ELASTIC_client, geojson_idioma, idioma)
        
        # --- Generacion e insercion de la Ficha de la Oliva en base a los datos insertados
        print(f'📥 Insertando ficha de La Oliva ({idioma})')

        await insercion_ficha_la_oliva_Qdrant(QDRANT_client, idioma)

        await insercion_ficha_la_oliva_Elastic(ELASTIC_client, idioma)
    
    
    
    # 🔑 Aquí FastAPI arranca de verdad
    yield

    # 🔑 Aquí se ejecuta al cerrar la API
    print("👋 FastAPI apagándose…")

async def procesar_consulta(consulta: str, user_id: str, idioma: str):

    # Se limpia la consulta de signos innecesarios
    consulta = limpiar_signos(consulta)
    # session_id 
    try:
        session_id = f"{user_id}"
    except:
        return JSONResponse(status_code=400, content={"error": "No existe session_id en la cookie"}) 
    # Embedding consulta
    try: 
        consulta_embedded = list(dense_embedding_model.embed(consulta))[0]

    except Exception as e:
        print(f'Error en la generacion de embeddings : {e}')
        return JSONResponse(status_code=400, content={"error": f"Problema en la generacion de embeddings --{e}"})
    
    try:
        respuesta_orquestrador = await orquestador_RAG(query_embedding=consulta_embedded,
                                         qdrant_client=QDRANT_client,
                                         redis_client=r,
                                         session_id=session_id,
                                         consulta=consulta,
                                         Elastic_client=ELASTIC_client,
                                         idioma=idioma)
        
        RAG_behaviour = respuesta_orquestrador.get("RAG_behaviour")

        if respuesta_orquestrador['json_payload']:
            titulo = respuesta_orquestrador.get('json_payload', None).get('titulo', 'No hay titulo disponible')

    except Exception as e:
        print(f'Error en la consulta a Qdrant MAIN : {e}')
        return JSONResponse(status_code=400, content={"error": f"Problema en la consulta a Qdrant --{e}"})
    
    try:
        logging_consultas('/app/datos/log_consultas.parquet',consulta, respuesta_orquestrador['score'], respuesta_orquestrador['RAG_behaviour'], idioma, user_id)
    except Exception as e:
        print(f'Error en el logging de consultas : {e}')
        return JSONResponse(status_code=400, content={"error": f"Problema en el logging de consultas --{e}"})

    try:
        # Recuperacion conversacion de chat ---- 4 interacciones unicamente
        conversacion = await r.lrange(f"session:{session_id}:chat", -8,-1) 
        conversacion = [json.loads(m.decode("utf-8")) for m in conversacion]

    except Exception as e:
        print(f'Error en la recuperacion de la conversacion : {e}')
        return JSONResponse(status_code=400, content={"error": f"Problema en la recuperacion de la conversacion --{e}"})
    
    # Funcion para enviar los botones al front end
    async def botones_event_generator(respuesta_botones):
            yield json.dumps(respuesta_botones) + "\n"

    # Botones -> Chat
    if RAG_behaviour == 'Retrieval':
        try:
            await borrar_objeto_redis(r, session_id)  # limpia antes de insertar
            print("🔎 Tipo de json_payload:", type(respuesta_orquestrador['json_payload']))
            print("🔑 Claves disponibles:", getattr(respuesta_orquestrador['json_payload'], "keys", lambda: "no .keys disponible")())
            print("🧾 Contenido json_payload:", respuesta_orquestrador['json_payload'])
            print("🌍 Idioma recibido:", idioma)

            print("--------Respuesta orquestrador: \n\n",respuesta_orquestrador['json_payload'])

            respuesta_orquestrador["RAG_behaviour"] = "Contextual"
            # Se formatea el objeto para que se almacene en redis con el formato correcto
            try:
                await insercion_objecto_redis(r, respuesta_orquestrador, session_id, idioma)
            except Exception as e:
                return JSONResponse(status_code=400, content={"error": f"Problema en la insercion del objeto en Retrieval --{e}"})
            # Asegurarse de que hay opciones
            opciones = respuesta_orquestrador.get("opciones")
            
            if idioma == 'esp':
                titulo = respuesta_orquestrador['json_payload'].get("titulo")
                texto = f"¿Qué quiere saber sobre {titulo}? \n\nSeleccione una opcion:"
            elif idioma == 'ing':
                titulo = respuesta_orquestrador['json_payload'].get("title")
                texto = f"What do you want to know about {titulo}? \n\nSelect an option:"
            elif idioma == 'ale':
                titulo = respuesta_orquestrador['json_payload'].get("titel")
                texto = f"Was möchten Sie über {titulo} wissen? \n\nWählen Sie eine Option:"
            else:  # 'fra'
                titulo = respuesta_orquestrador['json_payload'].get("titre")
                texto = f"Que voulez-vous savoir sur {titulo}? \n\nSélectionnez une option:"
                

            respuesta_botones = {
                "message": {
                    "role": "assistant",
                    "type": "seleccion_categoria",
                    "content": json.dumps({
                        "texto": texto,
                        "opciones": opciones
                    }, ensure_ascii=False)
                }
            }       
            # Se guarda tanto la consulta del usuario como la pregunta
            await guardar_bloque_conversacion(r, session_id, consulta, texto)    

            return StreamingResponse(botones_event_generator(respuesta_botones), media_type="application/json")
        except Exception as e:
            return JSONResponse(status_code=400, content={"error": f"Problema en la seccion Retrieval --{e}"})
    # Botones -> Chat
    elif RAG_behaviour == 'Validacion':
        try:
            # Asegurarse de que hay opciones
            opciones = list(set(respuesta_orquestrador.get("opciones")))

            if idioma == 'esp':
                titulo = respuesta_orquestrador['json_payload'].get("titulo")
                texto = f"Creo que necesito un poco más de contexto. ¿Podría orientarme seleccionando una de estas opciones?:"
            elif idioma == 'ing':
                titulo = respuesta_orquestrador['json_payload'].get("title")
                texto = f"I’m not entirely sure what you mean. Could you please help me by selecting one of the following options?"
            elif idioma == 'ale':
                titulo = respuesta_orquestrador['json_payload'].get("titel")
                texto = f"Ich bin mir nicht ganz sicher, was Sie meinen. Könnten Sie mir bitte helfen, indem Sie eine der folgenden Optionen auswählen"
            else:  # 'fra'
                titulo = respuesta_orquestrador['json_payload'].get("titre")
                texto = f"Je ne suis pas certain de bien comprendre votre demande. Pourriez-vous m’aider en sélectionnant l’une des options suivantes ?"

            respuesta_botones = {
                "message": {
                    "role": "assistant",
                    "type": "seleccion_entidad",
                    "content": json.dumps({
                        "texto": texto,
                        "opciones": opciones
                    }, ensure_ascii=False)
                }
            }

            # Se guarda tanto la consulta del usuario como la pregunta
            await guardar_bloque_conversacion(r, session_id, consulta, texto)    

            return StreamingResponse(botones_event_generator(respuesta_botones), media_type="application/json")
        except Exception as e:
                return JSONResponse(status_code=400, content={"error": f"Problema en la seccion Validacion --{e}"})
    
    elif RAG_behaviour == 'Contextual':
        try:
            # --- Extrae el campo correspondiente del objeto cacheado ---
            respuesta_contextualizada = extraccion_campo_objeto_cacheado(consulta, contexto=respuesta_orquestrador['json_payload'], idioma=idioma)

            # 🧩 Si no encaja ninguna palabra clave, se reinicia el flujo internamente
            if respuesta_contextualizada in ["NO_HAY_PALABRA_CLAVE", "NO_HAY_CONTENIDO"]:
                print('ENTRANDO EN BORRADO DEL OBJETO')
                await borrar_objeto_redis(r, session_id)

                print("⚠️ Reiniciando flujo internamente tras borrar el contexto")

                # 🔁 Reejecuta el flujo directamente sin HTTP ni Request manual
                return await procesar_consulta(consulta, user_id, idioma)

            # --- Si sí hay palabra clave, preparamos la respuesta ---
            opciones = respuesta_orquestrador.get("opciones")

            titulo = respuesta_orquestrador['json_payload'].get("titulo")
            
            if idioma == 'esp':
                titulo = respuesta_orquestrador['json_payload'].get("titulo")
                texto = f"{respuesta_contextualizada.get('content', 'Parece que el contenido está vacío')}\n\n¿Le gustaría saber algo más sobre {titulo}?"
            elif idioma == 'ing':
                titulo = respuesta_orquestrador['json_payload'].get("title")
                texto = f"{respuesta_contextualizada.get('content', 'Seems that the content is empty')}\n\nWould you like to know more about {titulo}?"
            elif idioma == 'ale':
                titulo = respuesta_orquestrador['json_payload'].get("titel")
                texto = f"{respuesta_contextualizada.get('content', 'Es scheint, dass der Inhalt leer ist')}\n\nMöchten Sie mehr über {titulo} erfahren?"
            else:  # fra
                titulo = respuesta_orquestrador['json_payload'].get("titre")
                texto = f"{respuesta_contextualizada.get('content', 'Il semble que le contenu soit vide')}\n\nSouhaitez-vous en savoir plus sur {titulo}?"


            respuesta_botones = {
                "message": {
                    "role": "assistant",
                    "type": "seleccion_entidad",
                    "content": json.dumps({
                        "texto": texto,
                        "opciones": opciones
                    }, ensure_ascii=False)
                }
            }

            # Guarda conversación correctamente (solo el texto, no el dict completo)
            await guardar_bloque_conversacion(
                r, session_id, consulta, respuesta_contextualizada.get("content", "")
            )

            return StreamingResponse(botones_event_generator(respuesta_botones), media_type="application/json")

        except Exception as e:
            print(f"❌ Error interno en CASO 2: {repr(e)}")
            return JSONResponse(
                status_code=400,
                content={"error": f"Problema en la seccion Contextual --{e}"}
            )
        
    elif RAG_behaviour == 'Keyword':
        try:
            print("🧾 Contenido json_payload:", respuesta_orquestrador)
            print("🌍 Idioma recibido:", idioma)
            opciones = respuesta_orquestrador.get("opciones")

            if idioma == 'esp':
                texto = f"¡Perfecto! He visto que ha mencionado «{respuesta_orquestrador.get('keyword')}», y justo tengo algunas opciones relacionadas que podrían interesarle:"
            elif idioma == 'ing':
                texto = f"Great! You mentioned «{respuesta_orquestrador.get('keyword')}», and I’ve found a few related options you might like:"
            elif idioma == 'ale':
                texto = f"Super! Sie haben «{respuesta_orquestrador.get('keyword')}» erwähnt, und ich habe dazu passende Möglichkeiten gefunden:"
            else:  # 'fra'
                texto = f"Super ! Vous avez mentionné «{respuesta_orquestrador.get('keyword')}» , et j’ai justement trouvé quelques options associées :"
                

            respuesta_botones = {
                "message": {
                    "role": "assistant",
                    "type": "seleccion_entidad",
                    "content": json.dumps({
                        "texto": texto,
                        "opciones": opciones
                    }, ensure_ascii=False)
                }
            }

            await guardar_bloque_conversacion(r, session_id, consulta, texto)
            return StreamingResponse(botones_event_generator(respuesta_botones), media_type="application/json")
        except Exception as e:
            return JSONResponse(status_code=400, content={"error": f"Problema en la seccion Keyword --{e}"})

    elif RAG_behaviour == 'Conversacional':
        try:

            if idioma == 'esp':
                instruccion = "Conversa brevemente en español con el usuario, siempre que la pregunta esté relacionada con el municipio de La Oliva y sus pueblos. Responde siempre en español."
            elif idioma == 'ing':
                instruccion = "Chat briefly with the user, as long as the question relates to the Municipality of La Oliva and its villages. Always respond in English."
            elif idioma == 'ale':
                instruccion = "Führen Sie ein kurzes Gespräch mit dem Benutzer, solange die Frage im Zusammenhang mit der Gemeinde La Oliva und ihren Dörfern steht. Antworten Sie immer auf Deutsch."
            else:  # 'fra'
                instruccion = "Discutez brièvement avec l’utilisateur, tant que la question concerne la municipalité de La Oliva et ses villages. Répondez toujours en français."
            
            system_msg = {
                "role": "system",
                "content": instruccion
            }

            print('System MSG:',system_msg)
            if not isinstance(system_msg, dict):
                print(f"⚠️ No se encontró campo contextual ('{consulta}') — system_msg vacío.")
                # Evitar pasar string a Ollama
                system_msg = {"role": "system", "content": "No se encontró información específica, pero puedo ofrecer una descripción general."}
        except Exception as e:
                return JSONResponse(status_code=400, content={"error": f"Problema en la seccion Conversacional --{e}"})
    
    elif RAG_behaviour == "Cat_no_objeto":

        try:
            nombres_legibles = {
                "playa": "Playas",
                "natural": "Parajes Naturales",
                "pueblo": "Pueblos",
                "arq": "Elementos Arquitectónicos",
                "evento": "Eventos"
            }
            # Asegurarse de que hay opciones
            categoria_formateada = nombres_legibles[respuesta_orquestrador['categoria']]
            opciones = respuesta_orquestrador.get("opciones")

            if idioma == 'esp':
                instruccion = f"Intuyo que desea explorar las distintas opciones dentro de la categoría {categoria_formateada}. Esta categoría contiene {respuesta_orquestrador['len_categoria']} elementos. A continuación, le muestro {len(opciones)} ejemplos aleatorios:"
            elif idioma == 'ing':
                instruccion = f"I sense you’d like to explore the different options within the {categoria_formateada} category. This category contains {respuesta_orquestrador['len_categoria']} items. Here are {len(opciones)} random examples:"
            elif idioma == 'ale':
                instruccion = f"Ich habe den Eindruck, dass Sie die verschiedenen Möglichkeiten in der Kategorie {categoria_formateada} erkunden möchten. Diese Kategorie enthält {respuesta_orquestrador['len_categoria']} Einträge. Hier sind {len(opciones)} zufällige Beispiele:"
            else:  # 'fra'
                instruccion = f"J’ai l’impression que vous souhaitez découvrir les différentes options de la catégorie {categoria_formateada}. Cette catégorie contient {respuesta_orquestrador['len_categoria']} éléments. Voici {len(opciones)} exemples aléatoires :"

            respuesta_botones = {
                "message": {
                    "role": "assistant",
                    "type": "seleccion_entidad",
                    "content": json.dumps({
                        "texto": instruccion,
                        "opciones": opciones
                    }, ensure_ascii=False)
                }
            }

            # Se guarda tanto la consulta del usuario como la pregunta
            await guardar_bloque_conversacion(r, session_id, consulta, instruccion)    

            return StreamingResponse(botones_event_generator(respuesta_botones), media_type="application/json")
        except Exception as e:
                return JSONResponse(status_code=400, content={"error": f"Problema en la seccion Cat_no_objeto --{e}"})

    else:
        system_msg = {
                "role": "system",
                "content": ""
            }
        
    # Generador que produce solo el contenido
    async def event_generator():
        # Buffer para guardar el mensaje en stream
        buffer = {"role": "assistant", "content": ""}
        async with semaphore:
            async for chunk in olivai_response_stream(
                OLLAMA_HOST=OLLAMA_HOST,
                OLLAMA_PORT=OLLAMA_PORT,
                modelo_ollama=modelo_ollama,
                consulta=consulta,
                conversacion=conversacion,
                system_msg=system_msg
            ):
                content = chunk.get("message", {}).get("content", "")
                buffer["content"] += content
                yield json.dumps(chunk) + "\n"

        # Insercion del buffer formateado como la respuesta del modelo       
        await guardar_bloque_conversacion(r, session_id, consulta, buffer["content"])           

    return StreamingResponse(event_generator(), media_type="application/json")


# Activacion de la API: uvicorn Test_FastApi:app --reloads
app = FastAPI(lifespan=lifespan)
semaphore = asyncio.Semaphore(1)  # Permite solo 1 tareas concurrente para que Ollama no se sature

# =================================================================
# MODIFICAR PARA DESPLIEGUE!----!!! TODO
# =================================================================
# --- Configuración CORS --- 
origins = [
    "http://localhost:4200",     # frontend local (Angular / React)
    "http://192.168.100.201:4200", # si accede por IP en LAN
    "http://127.0.0.1:4200",
    "*"  # solo para pruebas — luego restringe esto en producción
]

# =================================================================
# MODIFICAR PARA DESPLIEGUE!----!!! TODO
# =================================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,       # dominios permitidos
    allow_credentials=True,
    allow_methods=["*"],         # métodos permitidos (GET, POST, etc.)
    allow_headers=["*"],         # cabeceras permitidas
)

@app.get("/health") # ENDPOINT PARA VERIFICAR QUE LA APP FUNCIONA
def health():
    return {"ok": True}

# Endpoint en stream idioma --> ES
@app.post("/olviaAI_STREAM_es")
async def olviaAI_stream_es(request: Request):

    try:
        data = await request.json()
        print("📦 Body recibido:", data)
    except:
        return JSONResponse(status_code=400,content={"error": "El body no es un JSON válido"})
    
    # Verificacion de que el body del JSON posee consulta
    consulta = data.get("consulta")
    
    # Como valor default, idioma español.
    idioma = str(data.get("idioma", "esp"))
    if not consulta:
        return JSONResponse(
            status_code=400,
            content={"error": "Falta el campo 'consulta' en el JSON"}
        )
    
    # Generacion del UUID para los usuarios y sus sesiones
    client_ip = request.client.host or "0.0.0.0"
    # Id con IP mas token session
    user_id = f'{uuid.uuid5(uuid.NAMESPACE_DNS, client_ip)}'

    return await procesar_consulta(consulta, user_id, idioma)

    





