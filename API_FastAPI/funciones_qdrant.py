from qdrant_client import QdrantClient, models
import uuid
import json
import pandas as pd

from funciones_elasticsearch import *
from funciones_datos import *

QDRANT_client = QdrantClient(url="http://localhost:6333")


async def insert_qdrant_data(client, dense_embedding_model, geojson_data: dict, idioma: str = "esp", nombre_coleccion: str = 'LA_OLIVA'):
    
    if idioma in ("esp", "ing"):
        nombre_coleccion = f"{nombre_coleccion}_{idioma}"
    else:
        raise ValueError("Idioma incorrecto en insercion_datos_ElasticS: usa 'esp' o 'ing'")

    #if client.collection_exists(collection_name=nombre_coleccion):
    #    client.delete_collection(collection_name=nombre_coleccion)

    dimension = len(list(dense_embedding_model.embed("ejemplo"))[0])
    
    client.recreate_collection(
        collection_name= nombre_coleccion,
        vectors_config= {
            "titulo": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
            "resumen_informativo": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
            "historia": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
            "oferta_gastronomica": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
            "origen_geologico": models.VectorParams(size=dimension,distance=models.Distance.COSINE),

        },
        )
    qdrant_points, _ = prepare_bulk_qdrant_elastic(geojson_data,
                                                   db='qdrant',
                                                   dense_embedding_model=dense_embedding_model)

    # Insercion de datos en batch
    try:
        client.upsert( collection_name=nombre_coleccion,
            points=qdrant_points
        )
    except Exception as e:
        raise RuntimeError(f'Error en la la insercion de datos en Qdrant: {e}')


async def consulta_qdrant_embedding(qdrant_client: QdrantClient, query_embedding, nombre_coleccion="LA_OLIVA_esp"):
    
    score = 0.0
    top1 = None

    # ---- Busqueda en QDrant: descripcion
    try:
        res_desc = qdrant_client.query_points(
            collection_name=nombre_coleccion,
            query=query_embedding,
            using="texto_es",
            with_payload=True,
            limit=3
        )
    except Exception as e:
        raise Exception(f"[Qdrant descripcion] Error en consulta: {e}")

    # ---- Busqueda en QDrant: titulo
    try:
        res_titulo = qdrant_client.query_points(
            collection_name=nombre_coleccion,
            query=query_embedding,
            using="texto_en",
            with_payload=True,
            limit=3
        )
    except Exception as e:
        raise Exception(f"[Qdrant titulo] Error en consulta: {e}")

    # ---- Obtencion de candidatos
    try:
        candidatos = []
        if res_desc and res_desc.points:
            candidatos += res_desc.points
        if res_titulo and res_titulo.points:
            candidatos += res_titulo.points

        if candidatos:
            candidatos = sorted(candidatos, key=lambda p: p.score, reverse=True)
            top1 = candidatos[0]
            score = top1.score
        
    except Exception as e:
        raise Exception(f"[Qdrant candidatos] Error al procesar resultados: {e}")

    return top1, score

async def buscar_contexto_ESP(query_embedding, qdrant_client, redis_client, session_id, consulta, Elastic_client) -> dict:

    index_name_elastic = "la_oliva"
    # Consulta en Qdrant para busqueda semantica por campo de texto extenso
    top1, score = await consulta_qdrant_embedding(qdrant_client=qdrant_client, query_embedding=query_embedding)
    
    # Se cachea el objeto de Redis para controla el flujo RAG
    objeto_cacheado = await redis_client.get(f"session:{session_id}:context")
    
    # ---- Caso 1: Alto umbral de similitud o titulo exacto en Elastic
    try:
        titulo_elastic = await consulta_titulo_elastic(Elastic_client=Elastic_client, user_input=consulta)
        if titulo_elastic:
            print("CASO 1: Titulo exacto encontrado en Elastic")
            logging_consultas
            return {
                "RAG_behaviour": "Retrieval",
                "payload_json": titulo_elastic,
                "score": 1.0
            }

        elif top1 and score >= 0.8:
            print("CASO 1: Contexto encontrado en Qdrant con alta similitud")
            return {
                "RAG_behaviour": "Retrieval",
                "payload_json": top1.payload,
                "score": score
            }
    except Exception as e:
        raise Exception(f"[Caso 1] Error: {e}")

    # ---- Caso 2: Objeto cacheado en Redis
    try:
        if objeto_cacheado:
            print("CASO 2: Objeto cacheado en Redis")
            return {
                "RAG_behaviour": "Contextual",
                "payload_json": objeto_cacheado,
                "score": score
            }
    except Exception as e:
        raise Exception(f"[Redis cache] Error al recuperar objeto cacheado: {e}")

    # ---- Busqueda en Elastic sin categoria
    try:
        resultado_Elastic = await busqueda_por_consulta_ElasticS(
                                                                    Elastic_client=Elastic_client,
                                                                    index_name=index_name_elastic,
                                                                    user_input=consulta
                                                                )
    except Exception as e:
        raise Exception(f"[Elastic] Error en busqueda inicial: {e}")
    
    try:
        titulos = ""
        if resultado_Elastic and "hits" in resultado_Elastic and "hits" in resultado_Elastic["hits"]:
            # Solo se extraen 3 titulos para validar los titulos
            titulos_lst = [hit["_source"].get("titulo") for hit in resultado_Elastic["hits"]["hits"]][0:3]
            titulos = ", ".join(titulos_lst)
    except Exception as e:
        raise Exception(f"[Elastic] Error al extraer titulos: {e}")

    # ---- Deteccion de categoria
    try:
        categoria_encontrada = await deteccion_categoria_ElasticS(consulta) 
    except Exception as e:
        raise Exception(f"[Elastic] Error en deteccion de categoria: {e}")
    
    # ---- Caso 4: Categoria encontrada sin cache
    try:
        if categoria_encontrada and objeto_cacheado is None:
            print("CASO 4: Categoria encontrada sin objeto cacheado")
            # Busqueda en Elastic con filtro por categoria (Generalmente, pregunta exploratoria)
            resultado_Elastic_con_categoria = await busqueda_por_consulta_ElasticS(Elastic_client=Elastic_client,
                                                                                   index_name=index_name_elastic,
                                                                                   user_input=consulta,
                                                                                   categoria_encontrada=categoria_encontrada
                                                                                    )
            
            titulos_con_categoria = [hit["_source"].get("titulo") for hit in resultado_Elastic_con_categoria["hits"]["hits"]]
            numero_titulos = len(titulos_con_categoria)

            return {
                "RAG_behaviour": "Conversacional",
                "opciones": None,
                "payload_string": f"La categoria {categoria_encontrada} tiene {numero_titulos} elementos. Algunos ejemplos son: {', '.join(titulos_con_categoria[0:8])}.",
                "score": score
            }
    except Exception as e:
        raise Exception(f"[Caso 4 con categoria] Error: {e}")

    # ---- Caso 3: Validacion de titulos
    try:
        if titulos and objeto_cacheado is None:
            print("CASO 3: Validacion de titulos")
            
            return {
                "RAG_behaviour": "Validar",
                "opciones": titulos,
                "payload_string": f"He encontrado estos elementos que podrían interesarte: {titulos}. \n\n¿A cuál te refieres?",
                "score": score
            }
        
    except Exception as e:
        raise Exception(f"[Caso 3] Error: {e}")


    # ---- Caso 5: Conversa sin contexto
    try:
        print("CASO 5: Conversa sin contexto")
        return {
            "RAG_behaviour": "Conversacional",
            "opciones": None,
            "payload_string": "Conversa escuetamente con el usuario",
            "score": score
        }
    except Exception as e:
        raise Exception(f"[Caso 4 sin contexto] Error: {e}")

async def extraer_categorias_y_titulos(client, nombre_coleccion="LA_OLIVA_esp") -> dict:

    categorias_dict = {}

    result, _ = client.scroll(
        collection_name=nombre_coleccion,
        with_payload=["categoria", "titulo"],  # Solo traemos estos campos
        with_vectors=False,
        limit=1000
    )
    # Construccion del diccionario categoria: [titulos]
    for point in result:
        categoria = point.payload.get("categoria")
        titulo = point.payload.get("titulo")

        if categoria and titulo:
            # Se crea la clave en caso de que no exista
            categorias_dict.setdefault(categoria, []).append(titulo)


    return categorias_dict

async def insercion_ficha_la_oliva_Qdrant(client, ficha_la_oliva:dict, nombre_coleccion:str = 'LA_OLIVA_esp')-> dict:

    encoder_name = "sentence-transformers/all-MiniLM-L6-v2"
    dense_embedding_model = TextEmbedding(model_name=encoder_name)

    try:
        # Embedding de la descripccion
        dense_vector_titulo = list( dense_embedding_model.embed(ficha_la_oliva['titulo']))[0]
        dense_vector_resumen_historia = list(dense_embedding_model.embed(ficha_la_oliva['historia']))[0]
        dense_vector_resumen_informativo = list(dense_embedding_model.embed(ficha_la_oliva['resumen_informativo']))[0]
        dense_vector_oferta_gastronomica = list(dense_embedding_model.embed(ficha_la_oliva['oferta_gastronomica']))[0]
    except Exception as e:
        raise RuntimeError(f'Error en la generacion de emebeddings {ficha_la_oliva["titulo"]}: {e}')

    # Insercion de datos
    try:
        client.upsert( collection_name=nombre_coleccion,
            points=[
                models.PointStruct(
                    id=ficha_la_oliva['globalid'],
                    payload = ficha_la_oliva,
                    vector={"titulo": dense_vector_titulo,
                            "resumen_informativo":dense_vector_resumen_informativo,
                            "oferta_gastronomica":dense_vector_oferta_gastronomica,
                            "historia":dense_vector_resumen_historia},
                ),
            ],
        )

    except Exception as e:
        raise RuntimeError(f'Error en la insercion de {ficha_la_oliva["titulo"]}: {e}')

