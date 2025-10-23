from API_FastAPI.funciones_redis import formateador_objeto_cacheado, recuperar_objeto_redis
from API_FastAPI.funciones_elasticsearch import busqueda_por_consulta_ElasticS, busqueda_por_keyword_ElasticS, consulta_titulo_elastic, deteccion_categoria_ElasticS, busqueda_por_categoria_elastic
from API_FastAPI.funciones_qdrant import consulta_qdrant_embedding
import json
import random


async def caso1_retrieval(titulo_elastic, top1, score):
    # ---- Caso 1: Alto umbral de similitud o titulo exacto en Elastic
    try:
        if titulo_elastic:
            print("CASO 1: Titulo exacto encontrado en Elastic")
            objeto_formateado = formateador_objeto_cacheado(titulo_elastic)
            return {
                "RAG_behaviour": "Retrieval",
                "json_payload": objeto_formateado,
                "opciones": objeto_formateado['campos_interes'],
                "score": 1.0
            }

        elif top1 and score >= 0.8:
            print("CASO 1: Contexto encontrado en Qdrant con alta similitud")
            objeto_formateado = formateador_objeto_cacheado(top1.payload)
            return {
                "RAG_behaviour": "Retrieval",
                "json_payload": objeto_formateado,
                "opciones": objeto_formateado['campos_interes'],
                "score": score
            }
    except Exception as e:
        raise Exception(f"Caso 1 Error: {e}")
    
async def caso2_cache(objeto_cacheado, score):
    try:
        if objeto_cacheado:
            # --- Normalizar json_payload ---
            raw_payload = objeto_cacheado.get("json_payload")
            if isinstance(raw_payload, str):
                try:
                    raw_payload = json.loads(raw_payload)
                except json.JSONDecodeError as e:
                    raise Exception(f"Error decodificando json_payload desde Redis: {e}")

            objeto_formateado = raw_payload
            print("CASO 2: Objeto cacheado en Redis")

            return {
                "RAG_behaviour": "Contextual",
                "json_payload": objeto_formateado,
                "opciones": objeto_formateado.get("campos_interes", []),
                "score": score
            }

    except Exception as e:
        raise Exception(f"Error al recuperar objeto cacheado: {e}")
    
async def caso3_validacion(titulos, objeto_cacheado, score):

    # ---- Caso 3: Validacion de titulos
    try:
        if titulos and objeto_cacheado is None:
            print("CASO 3: Validacion de titulos")
            
            return {
                "RAG_behaviour": "Validacion",
                "opciones": titulos,
                "json_payload": {'instruccion': 'Enumera los titulos facilitados'},
                "score": score
            }
        
    except Exception as e:
        raise Exception(f"[Caso 3] Error: {e}")
    
async def caso4_categoria_sin_objeto(categoria_encontrada, Elastic_client, index_name_elastic, score):

    try:
        print("CASO 4: Categoria encontrada sin objeto cacheado")
        # Busqueda en Elastic con filtro por categoria (Generalmente, pregunta exploratoria)
        resultado_Elastic_con_categoria = await busqueda_por_categoria_elastic(Elastic_client=Elastic_client,
                                                                                index_name=index_name_elastic,
                                                                                categoria_encontrada=categoria_encontrada
                                                                                )
        
        numero_titulos = len(resultado_Elastic_con_categoria)

        if numero_titulos >= 8:
            opciones_mostradas = 8
        else:
            opciones_mostradas = numero_titulos

        random_8_titulos = random.sample(resultado_Elastic_con_categoria, opciones_mostradas)

        return {
            "RAG_behaviour": "Cat_no_objeto",
            "opciones": random_8_titulos,
            "categoria": categoria_encontrada,
            "len_categoria" : numero_titulos,
            "json_payload": None,
            # Se guarda el score para posterior analisis de la similitud del coseno de las consultas
            "score": score
        }
    except Exception as e:
        raise Exception(f"[Caso 4] Error: {e}")

async def caso5_keyword(titulos, keyword,score):
    try:
        print("CASO 6: Búsqueda por palabra clave")

        return {
            "RAG_behaviour": "Keyword",
            "opciones": titulos,
            "json_payload": None,
            "keyword": keyword,
            "score": score
        }

    except Exception as e:
        raise Exception(f"[Caso 6] Error en búsqueda por keyword: {e}")
       
async def caso6_conversacional(score):

    try:
        print("CASO 6: Conversa sin contexto")
        return {
            "RAG_behaviour": "Conversacional",
            "opciones": None,
            "json_payload": {'instruccion': "Conversa escuetamente con el usuario siempre y cuando la pregunta este en el contexto del Muncipio de la Oliva y sus pueblos."},
            # Se guarda el score para posterior analisis de la similitud del coseno de las consultas
            "score": score
        }
    except Exception as e:
        raise Exception(f"[Caso 5] Error: {e}")



async def orquestador_RAG(query_embedding, qdrant_client, redis_client, session_id, consulta, Elastic_client, index_name_elastic: str ='la_oliva') -> dict:

    # Consulta en Qdrant 
    top1, score = await consulta_qdrant_embedding(qdrant_client=qdrant_client, query_embedding=query_embedding)
    # Consultas Elastic Search
    try:
        titulo_elastic = await consulta_titulo_elastic(Elastic_client=Elastic_client, user_input=consulta)
    except Exception as e:
        raise Exception(f"[Elastic] Error en la busqueda por titulo: {e}")
    try:
        resultado_Elastic = await busqueda_por_consulta_ElasticS(Elastic_client=Elastic_client, index_name=index_name_elastic, user_input=consulta)
    except Exception as e:
        raise Exception(f"[Elastic] Error en la busqueda por consulta: {e}")
    try:
        titulos_keyword, keyword_matched = await busqueda_por_keyword_ElasticS(Elastic_client=Elastic_client, consulta=consulta, index_name=index_name_elastic)
    except Exception as e:
        raise Exception(f"[Elastic] Error en la busqueda por keyword: {e}")
    # ---- Deteccion de categoria
    try:
        categoria_encontrada = await deteccion_categoria_ElasticS(consulta) 
    except Exception as e:
        raise Exception(f"[Elastic] Error en deteccion de categoria: {e}")

    try:
        titulos_por_consulta = ""
        if resultado_Elastic and "hits" in resultado_Elastic and "hits" in resultado_Elastic["hits"]:
            # Solo se extraen 3 titulos para validar los titulos
            titulos_lst = [hit["_source"].get("titulo") for hit in resultado_Elastic["hits"]["hits"]][0:3]
            titulos_por_consulta = titulos_lst
    except Exception as e:
        raise Exception(f"Error al extraer titulos de Elastic Search: {e}")
    
    # Se cachea el objeto de Redis para controla el flujo RAG
    objeto_cacheado = await recuperar_objeto_redis(redis_client, session_id)

    
    # ---- Caso 1: Alto umbral de similitud o titulo exacto en Elastic --- BOTONES
    if titulo_elastic or (top1 and score >= 0.8):
        return await caso1_retrieval(titulo_elastic,top1,score)  
    
    # ---- Caso 2: Objeto cacheado en Redis
    if objeto_cacheado:
        return await caso2_cache(objeto_cacheado, score)   
    
    # ---- Caso 3: Validacion de titulos ----- BOTONES
    if titulos_por_consulta and not keyword_matched:
        return await caso3_validacion(titulos_por_consulta,objeto_cacheado, score)
    
    # ---- Caso 4: Categoria encontrada sin cache ---- --- BOTONES
    if categoria_encontrada and objeto_cacheado is None:
        return await caso4_categoria_sin_objeto(categoria_encontrada, Elastic_client,index_name_elastic, score)
    
    # ---- Caso 5: Búsqueda por palabra clave ---- BOTONES
    if not categoria_encontrada and keyword_matched:

        resultado_keyword = await caso5_keyword(titulos_keyword, keyword_matched, score)

        return resultado_keyword
    
    # ---- Caso 6: Conversar sin contexto
    return await caso6_conversacional(score)