from qdrant_client import QdrantClient, models
import uuid
import json

from funciones_elasticsearch import *
from funciones_datos import *

QDRANT_client = QdrantClient(url="http://localhost:6333")


async def insert_qdrant_data(client, dense_embedding_model,geojson_data: dict, idioma: str = "ESP"):
    
    if idioma == 'ESP':
        nombre_coleccion = 'LA_OLIVA_ESP'
    else:
        nombre_coleccion = 'LA_OLIVA_ING'

    if client.collection_exists(collection_name=nombre_coleccion):
        client.delete_collection(collection_name=nombre_coleccion)

    dimension = len(list(dense_embedding_model.embed("ejemplo"))[0])
    
    client.create_collection(
        collection_name= nombre_coleccion,
        vectors_config= {
            "titulo": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
            "resumen_informativo": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
            "historia": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
            "oferta_gastronomica": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
            "origen_geologico": models.VectorParams(size=dimension,distance=models.Distance.COSINE),

        },
        )

    for feature in geojson_data['features']:
        try:
            # Diccionario para la extraccion de variables
            payload = dict(
                globalid=feature['properties'].get('globalid', '').replace('{', '').replace('}', ''),
                categoria=feature['properties'].get('categoria'),
                titulo=feature['properties'].get('denominacion'),
                enlace_maps=feature['properties'].get('enlace_maps', 'Sin enlace'),
                resumen_informativo=feature['properties'].get('resumen_informativo'),
                historia=feature['properties'].get('historia'),
                keywords=feature['properties'].get('keywords'),
                parking=feature['properties'].get('parking'),
                descripcion_parking=feature['properties'].get('descripcion_parking'),
                precio_entrada=feature['properties'].get('precio_entrada'),
                baños=feature['properties'].get('baños'),
                
                # Exclusivo pueblo
                oferta_gastronomica=feature['properties'].get('oferta_gastronomica'),
                recomendaciones=feature['properties'].get('recomendaciones'),
                
                # Exclusivo playas
                duchas=feature['properties'].get('duchas'),
                restauracion_en_la_playa=feature['properties'].get('restauracion_en_la_playa'),
                
                accesible_minusvalidos=feature['properties'].get('accesible_minusvalidos'),
                playa_piedra=feature['properties'].get('playa_piedra'),
                peligrosidad_playa=feature['properties'].get('peligrosidad_playa'),

                # Exclusivo Eventos
                web=feature['properties'].get('web'),
                mes=feature['properties'].get('mes'),

                # Exclusivo Paraje Natural
                origen_geologico=feature['properties'].get('origen_geologico'),
                oficina_de_informacion=feature['properties'].get('oficina_de_informacion'),
                restauracion_dentro_del_paraje=feature['properties'].get('restauracion_dentro_del_paraje'),
                
                # Exclusivo Arquitectura
                horario_apertura=feature['properties'].get('horario_apertura'),
                horario_cierre=feature['properties'].get('horario_cierre'),

                # Listas por tipo
                playas_lst=feature['properties'].get('playas_lst'),
                eventos_lst=feature['properties'].get('eventos_lst'),
                arquitectura_lst=feature['properties'].get('arquitectura_lst'),
                parajes_lst=feature['properties'].get('parajes_lst')
            )

            # Diccionario sin None
            payload = {k: v for k, v in payload.items() if v is not None}

        except Exception as e:
            raise(f'Error en extraccion de variables {payload['titulo']}: {e}')

        try:
            # Embedding de la descripccion
            dense_vector_titulo = list(dense_embedding_model.embed(payload['titulo']))[0]
            dense_vector_resumen_informativo = list(dense_embedding_model.embed(payload['resumen_informativo']))[0]
            dense_vector_historia = list(dense_embedding_model.embed(payload['historia']))[0]
            dense_vector_oferta_gastronomica = list(dense_embedding_model.embed(payload['oferta_gastronomica']))[0]
            dense_vector_origen_geologico = list(dense_embedding_model.embed(payload['origen_geologico']))[0]

        except Exception as e:
            raise(f'Error en la generacion de emebeddings {payload['titulo']}: {e}')

        # Insercion de datos
        try:
            client.upsert( collection_name=nombre_coleccion,
                points=[
                    models.PointStruct(
                        id=str(payload['globalid']),
                        payload = payload,
                        vector={"titulo": dense_vector_titulo,
                                "resumen_informativo":dense_vector_resumen_informativo,
                                "historia":dense_vector_historia,
                                "oferta_gastronomica":dense_vector_oferta_gastronomica,
                                "origen_geologico":dense_vector_origen_geologico},
                    ),
                ],
            )
        except Exception as e:
            raise(f'Error en la insercion de {payload['titulo']}: {e}')
    print(f"📥 Insertados {len(geojson_data['features'])} puntos en Qdrant")

async def consulta_qdrant_embedding(qdrant_client: QdrantClient, query_embedding, collection_name="LA_OLIVA_ESP"):
    
    score = 0.0
    top1 = None

    # ---- Busqueda en QDrant: descripcion
    try:
        res_desc = qdrant_client.query_points(
            collection_name=collection_name,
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
            collection_name=collection_name,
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

async def extraer_categorias_y_titulos(client, collection_name="LA_OLIVA_ESP") -> dict:#
    categorias_dict = {}

    result, _ = client.scroll(
        collection_name=collection_name,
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

async def ficha_actualizada_LA_OLIVA(client, dense_embedding_model)-> dict:

    cat_titulo_dict = await extraer_categorias_y_titulos(client)

    descripcion_es = f"""
    La Oliva es un municipio situado en el norte de la isla de Fuerteventura, en la provincia de Las Palmas, Canarias, España. 
    Su territorio se extiende sobre una amplia llanura de suelos fértiles y recibe su nombre por la histórica abundancia de acebuches, 
    es decir, olivos silvestres, que crecían en la zona.

    Dentro del municipio se han identificado y clasificado como “siete maravillas” distintas categorías que destacan por su relevancia 
    cultural, histórica y natural:

    - Arquitectura: La Oliva conserva {len(cat_titulo_dict['arq'])} elementos arquitectónicos.

    - Eventos: El municipio celebra {len(cat_titulo_dict['evento'])} eventos.

    - Paisajes Naturales: El patrimonio medioambiental de La Oliva incluye {len(cat_titulo_dict['natural'])} enclaves.

    - Playas: La costa del municipio cuenta con {len(cat_titulo_dict['playa'])} playas.

    - Pueblos: En el término municipal se localizan {len(cat_titulo_dict['pueblo'])} pueblos .

    - Alojamientos: La oferta turística incluye {len(cat_titulo_dict['alo'])} alojamientos.
    """

    descripcion_en = f"""
    La Oliva is a municipality located in the north of the island of Fuerteventura, in the province of Las Palmas, Canary Islands, Spain. 
    Its territory extends over a wide plain of fertile land and owes its name to the historical abundance of wild olive trees, 
    known locally as "acebuches", that once grew in the area.

    Within the municipality, seven categories—referred to as the “seven wonders” have been identified and classified for their 
    cultural, historical, and natural significance:

    - Architecture: La Oliva preserves {len(cat_titulo_dict['arq'])} architectural landmarks of notable interest.

    - Events: The municipality hosts {len(cat_titulo_dict['evento'])} events of great cultural and social importance.

    - Natural Landscapes: La Oliva’s environmental heritage includes {len(cat_titulo_dict['natural'])} sites of significant ecological and scenic value.

    - Beaches: The coastline of the municipality features {len(cat_titulo_dict['playa'])} beaches of high natural and tourist appeal.

    - Villages: Across the municipality there are {len(cat_titulo_dict['pueblo'])} traditional villages and settlements of cultural and ethnographic interest.

    - Accommodations: The local tourism offer comprises {len(cat_titulo_dict['alo'])} accommodations, which contribute both to the local economy and to the experience of visitors.
    """

    ficha_LA_OLIVA = {
            "categoria": "FAQ",
            "titulo": "Municipio de La Oliva",
            "descripcion": descripcion_es,
            "enlace_maps": "https://www.google.com/maps/place/La+Oliva,+Las+Palmas/@28.6098745,-13.9510586,11z",
            "descripcion_eng": descripcion_en,
            "globalid" : str(uuid.uuid4())
            }
    
    nombre_coleccion = 'LA_OLIVA'

    try:
        # Embedding de la descripccion
        dense_vector_titulo = list(dense_embedding_model.embed(ficha_LA_OLIVA['titulo']))[0]
        dense_vector_es = list(dense_embedding_model.embed(ficha_LA_OLIVA['descripcion']))[0]
        dense_vector_en = list(dense_embedding_model.embed(ficha_LA_OLIVA['descripcion_eng']))[0]
    except Exception as e:
        raise(f'Error en la generacion de emebeddings {ficha_LA_OLIVA["titulo"]}: {e}')

    # Insercion de datos
    try:
        client.upsert( collection_name=nombre_coleccion,
            points=[
                models.PointStruct(
                    id=ficha_LA_OLIVA['globalid'],
                    payload = {
                    "categoria": ficha_LA_OLIVA['categoria'],
                    "titulo" : ficha_LA_OLIVA['titulo'],
                    "descripcion" : ficha_LA_OLIVA['descripcion'],
                    "enlace_maps" : ficha_LA_OLIVA['enlace_maps'],
                    "descripcion_eng" : ficha_LA_OLIVA['descripcion_eng'],
                    "globalid": ficha_LA_OLIVA['globalid']
                    },
                    vector={"titulo": dense_vector_titulo,
                            "texto_es":dense_vector_es,
                            "texto_en":dense_vector_en},
                ),
            ],
        )

    except Exception as e:
        raise(f'Error en la insercion de {ficha_LA_OLIVA["titulo"]}: {e}')

    return ficha_LA_OLIVA

