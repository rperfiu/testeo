from qdrant_client import QdrantClient, models
import uuid

QDRANT_client = QdrantClient(url="http://localhost:6333")


async def insert_qdrant_data(client, dense_embedding_model,geojson_data: dict):
    
    nombre_coleccion = 'LA_OLIVA'

    if client.collection_exists(collection_name=nombre_coleccion):
        client.delete_collection(collection_name=nombre_coleccion)

    dimension = len(list(dense_embedding_model.embed("ejemplo"))[0])
    
    client.create_collection(
        collection_name= nombre_coleccion,
        vectors_config= {
            "titulo": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
            "texto_es": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
            "texto_en": models.VectorParams(size=dimension,distance=models.Distance.COSINE)
        },
        )

    for feature in geojson_data['features']:
        try:
            # EXTRACCION DE VARIABLES
            categoria = feature['properties']['categoria']
            if categoria == 'pueblo':
                titulo = 'Pueblo: ' + feature['properties']['denominacion']
            else:
                titulo = feature['properties']['denominacion']
            enlace_maps = feature['properties']['enlace_maps']
            globalid = feature['properties']['globalid'].replace('{', '').replace('}', '')
            
            # Los alojamientos no poseen descripcion
            descripcion = (feature['properties'].get('descripcion') or f'Alojamiento turistico llamado: {titulo}') \
                    .replace('$','').replace('@','').strip()
            descripcion_eng = (feature['properties'].get('descripcion_eng') or f'Hotel named: {titulo}') \
                    .replace('$','').replace('@','').strip()
        except Exception as e:
            raise(f'Error en extraccion de variables {titulo}: {e}')

        try:
            # Embedding de la descripccion
            dense_vector_titulo = list(dense_embedding_model.embed(titulo))[0]
            dense_vector_es = list(dense_embedding_model.embed(descripcion))[0]
            dense_vector_en = list(dense_embedding_model.embed(descripcion_eng))[0]
        except Exception as e:
            raise(f'Error en la generacion de emebeddings {titulo}: {e}')

        # Insercion de datos
        try:
            client.upsert( collection_name=nombre_coleccion,
                points=[
                    models.PointStruct(
                        id=globalid,
                        payload = {
                        "categoria": categoria,
                        "titulo" : titulo,
                        "descripcion" : descripcion,
                        "enlace_maps" : enlace_maps,
                        "descripcion_eng" : descripcion_eng,
                        "globalid": globalid

                        },
                        vector={"titulo": dense_vector_titulo,
                                "texto_es":dense_vector_es,
                                "texto_en":dense_vector_en},
                    ),
                ],
            )
        except Exception as e:
            raise(f'Error en la insercion de {titulo}: {e}')
    print(f"📥 Insertados {len(geojson_data['features'])} puntos en Qdrant")

async def buscar_contexto_ES(query_embedding, client) -> dict:
    # Búsqueda contra descripciones
    res_desc = client.query_points(
        collection_name="LA_OLIVA",
        query=query_embedding,
        using="texto_es",
        with_payload=True,
        limit=1
    )

    # Búsqueda contra titulo
    res_titulo = client.query_points(
        collection_name="LA_OLIVA",
        query=query_embedding,
        using="titulo",
        with_payload=True,
        limit=1
    )
    # GUARDAR LOS SCORES EN ALGUN SITIO TODO
    best_desc = res_desc.points[0]
    best_titulo = res_titulo.points[0]

    # Comparar scores
    if best_desc.score >= best_titulo.score:
        return best_desc.payload, best_desc.score
    else:
        return best_titulo.payload, best_titulo.score

async def extraer_categorias_y_titulos(client, collection_name="LA_OLIVA") -> dict:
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
            "titulo": "Municipio de La Oliva -- Informacion sobre la Oliva -- ¿Que son las 7 maravillas? --¿Que son las siete maravillas?",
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

