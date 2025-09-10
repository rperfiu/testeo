from qdrant_client import QdrantClient, models



async def insert_qdrant_data(client, dense_embedding_model,geojson_data: dict):
    
    nombre_coleccion = 'LA_OLIVA'

    # Se crea la coleccion si no existe
    if not client.collection_exists(collection_name=nombre_coleccion):

        dimension = len(list(dense_embedding_model.embed("ejemplo"))[0])
        
        client.create_collection(
            collection_name= nombre_coleccion,
            vectors_config= {
                "texto_es": models.VectorParams(size=dimension,distance=models.Distance.COSINE),
                "texto_en": models.VectorParams(size=dimension,distance=models.Distance.COSINE)
            },
            )

    for feature in geojson_data['features']:
        try:
            # EXTRACCION DE VARIABLES
            titulo = feature['properties']['denominacion']
            enlace_maps = feature['properties']['enlace_maps']
            globalid = feature['properties']['globalid'].replace('{', '').replace('}', '')
            categoria = feature['properties']['categoria']
            # Los alojamientos no poseen descripcion
            descripcion = (feature['properties'].get('descripcion') or f'Alojamiento turistico llamado: {titulo}') \
                    .replace('$','').replace('@','').strip()
            descripcion_eng = (feature['properties'].get('descripcion_eng') or f'Hotel named: {titulo}') \
                    .replace('$','').replace('@','').strip()
        except Exception as e:
            raise(f'Error en extraccion de variables {titulo}: {e}')

        try:
            # Embedding de la descripccion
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
                        "descripcion_eng" : descripcion_eng

                        },
                        vector={"texto_es":dense_vector_es,
                                "texto_en":dense_vector_en},
                    ),
                ],
            )
        except Exception as e:
            raise(f'Error en la insercion de {titulo}: {e}')
    print(f"📥 Insertados {len(geojson_data['features'])} puntos en Qdrant")