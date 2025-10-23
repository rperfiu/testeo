from API_FastAPI.funciones_datos import prepare_bulk_qdrant_elastic

import uuid
import json
import pandas as pd

from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models


#QDRANT_client = QdrantClient(url="http://localhost:6333")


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

async def consulta_qdrant_embedding(qdrant_client:QdrantClient, query_embedding, nombre_coleccion="LA_OLIVA_esp"):
    
    candidato_score = 0.0
    candidato = None

    embedding_fields = ['historia', 'oferta_gastronomica', 'origen_geologico', 'resumen_informativo', 'titulo']

    resultados = []
    for field in embedding_fields:

        resultado_consulta = qdrant_client.query_points(
            collection_name=nombre_coleccion,
            query=query_embedding,
            using=field,
            with_payload=True,
            limit=3
        )
        if resultado_consulta and resultado_consulta.points:
                resultados.extend(resultado_consulta.points)

    # Luego puedes quedarte con el mejor resultado:
    top_resultado = sorted(resultados, key=lambda p: p.score, reverse=True)
    candidato = top_resultado[0]
    candidato_score = candidato.score

    return candidato, candidato_score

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
        print(f"✅ Ficha de la Oliva insertada en Qdrant")

    except Exception as e:
        raise RuntimeError(f'Error en la insercion de {ficha_la_oliva["titulo"]}: {e}')

