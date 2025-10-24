from API_FastAPI.funciones_datos import limpiar_signos, prepare_bulk_qdrant_elastic

from elasticsearch.helpers import async_bulk, BulkIndexError
from elasticsearch import AsyncElasticsearch

async def insercion_datos_ElasticS(es_client: AsyncElasticsearch, geojson_data: dict, idioma: str='esp', index_name: str ='la_oliva'):

    if idioma in ("esp", "ing"):
        index_name = f"{index_name}_{idioma}"
    else:
        raise ValueError("Idioma incorrecto en insercion_datos_ElasticS: usa 'ESP' o 'ING'")

    # Comprobacion de la existencia del indice
    if await es_client.indices.exists(index=index_name):
        await es_client.indices.delete(index=index_name)  # Eliminas el indice para evitar duplicados
    # Creacion del indice si no existe
    try:
        await  es_client.indices.create(
                index=index_name,
                body={
                        "mappings": {
                            "properties": {
                                # Generales
                                "globalid": {"type": "keyword"},
                                "categoria": {"type": "text", "fields": {"raw": {"type": "keyword"}}},
                                "titulo": {"type": "text", "fields": {"raw": {"type": "keyword"}}},
                                "enlace_maps": {"type": "keyword"},
                                "resumen_informativo": {"type": "text"},
                                "historia": {"type": "text"},
                                "keywords": {"type": "text", "fields": {"raw": {"type": "keyword"}}},
                                "parking": {"type": "keyword"},
                                "descripcion_parking": {"type": "text"},
                                "precio_entrada": {"type": "float"},
                                "baños": {"type": "text"},

                                # Exclusivo pueblo
                                "oferta_gastronomica": {"type": "text"},
                                "recomendaciones": {"type": "text"},

                                # Exclusivo playas
                                "duchas": {"type": "boolean"},
                                "restauracion_en_la_playa": {"type": "boolean"},
                                "accesible_minusvalidos": {"type": "boolean"},
                                "playa_piedra": {"type": "text"},
                                "peligrosidad_playa": {"type": "keyword"},

                                # Exclusivo eventos
                                "web": {"type": "keyword"},
                                "mes": {"type": "keyword"},

                                # Exclusivo paraje natural
                                "origen_geologico": {"type": "text"},
                                "oficina_de_informacion": {"type": "text"},
                                "restauracion_dentro_del_paraje": {"type": "boolean"},

                                # Exclusivo arquitectura
                                "horario_apertura": {"type": "keyword"},
                                "horario_cierre": {"type": "keyword"},

                                # Listas por tipo
                                "playas_lst": {"type": "keyword"},
                                "eventos_lst": {"type": "keyword"},
                                "arquitectura_lst": {"type": "keyword"},
                                "parajes_lst": {"type": "keyword"}
                            }
                        }
                    }
                )
    except Exception as e:
            raise RuntimeError(f'Error en el mapping de Elastic Search: {e}')
    _ , elastic_actions = prepare_bulk_qdrant_elastic(geojson_data,
                                                        db='elastic'
                                                        )
    
    try:
        success, errors = await async_bulk(es_client, elastic_actions, raise_on_error=False)
        print(f"✅ Indexados: {success}, ❌ Errores: {len(errors)}")
        if errors:
            for e in errors[:5]:  # muestra los primeros 5 errores
                print("Error:", e)
    except BulkIndexError as e:
        print("BulkIndexError:", e.errors)

async def deteccion_categoria_ElasticS(user_input: str):
    """
    Detecta si la consulta hace referencia a una categoría general (playas, pueblos, eventos, etc.)
    comparando palabra por palabra.
    """
    # 🔹 Limpieza del texto
    texto = limpiar_signos(user_input.lower())
    palabras = texto.split()

    categorias = {
        "playa": ["playa", "playas"],
        "natural": ["parque", "parques", "paisaje", "paisajes", "mirador", "miradores", "barranco", "barrancos", "cueva", "cuevas", "paraje", "parajes"],
        "pueblo": ["pueblo", "pueblos", "asentamiento", "asentamientos"],
        "arq": ["monumento", "monumentos", "museo", "museos", "castillo", "edificios"],
        "evento": ["evento", "eventos", "fiesta", "fiestas", "feria", "ferias", "festival", "festivales"]
    }

    # 🔍 Buscamos coincidencias palabra por palabra
    for palabra in palabras:
        for categoria, keywords in categorias.items():
            if palabra in keywords:
                print(f"✅ Categoria '{categoria}' detectada por palabra '{palabra}'")
                return categoria

    return None

async def busqueda_por_consulta_ElasticS(Elastic_client: AsyncElasticsearch, user_input: str, fields=None, categoria_encontrada=None, umbral_score=11, idioma: str='esp', index_name: str ='la_oliva'):

    if idioma in ("esp", "ing"):
        index_name = f"{index_name}_{idioma}"
    else:
        raise ValueError("Idioma incorrecto en insercion_datos_ElasticS: usa 'ESP' o 'ING'")
    
    if fields is None:
        fields = ["titulo^6", # ^6 hace que pese mas el match aqui. 
                  "categoria^3",
                  "keywords^6",
                  "resumen_informativo",
                  "historia",
                  "origen_geologico"]  
    # Construir la query
    query = {
        "query": {
            "bool": {
                "must": {
                    "multi_match": {
                        "query": user_input,
                        "fields": fields
                    }
                }
            }
        }
    }
    # Añadir filtro si corresponde
    if categoria_encontrada:
        query["query"]["bool"]["filter"] = {"term": {"categoria": categoria_encontrada}}
    
    # Ejecutar búsqueda
    res = await Elastic_client.search(index=index_name, body=query)

    # Filtrar los resultados

    res["hits"]["hits"] = [h for h in res["hits"]["hits"] if h["_score"] >= umbral_score]

    return res

async def busqueda_por_categoria_elastic(Elastic_client: AsyncElasticsearch, categoria_encontrada, idioma: str='esp', index_name: str ='la_oliva'):
    """
    Realiza una búsqueda simple en Elasticsearch filtrando por categoría.
    Devuelve títulos y categorías asociadas.
    """

    if idioma in ("esp", "ing"):
        index_name = f"{index_name}_{idioma}"

    if not categoria_encontrada:
        raise ValueError("Debe especificarse una categoría válida")

    query = {
        "size": 200,
        "_source": ["titulo"],
        "query": {
            "term": {
                "categoria.raw": categoria_encontrada
            }
        }
    }

    res = await Elastic_client.search(index=index_name, body=query)

    # Extraer títulos
    titulos = [hit["_source"].get("titulo") for hit in res["hits"]["hits"]]
    print(f"✅ Encontrados {len(titulos)} resultados en la categoría '{categoria_encontrada}'")

    return titulos

async def busqueda_por_keyword_ElasticS(Elastic_client, consulta: str, idioma: str = 'esp', index_name: str = 'la_oliva'):
    """
    Busca documentos en Elasticsearch por coincidencia en el campo 'keywords'.
    Devuelve títulos y categorías asociadas al término.
    """
    if idioma in ("esp", "ing"):
        index_name = f"{index_name}_{idioma}"
    else:
        raise ValueError("Idioma incorrecto: usa 'ESP' o 'ING'")

    query = {
        "size": 50,
        "_source": ["titulo", "keywords"],
        "query": {
            "match": {
                "keywords": {
                    "query": consulta,
                    "fuzziness": "AUTO"
                }
            }
        }
    }
    res = await Elastic_client.search(index=index_name, body=query)

    titulos = [hit["_source"].get("titulo") for hit in res["hits"]["hits"]]

    palabras_consulta = [p.lower() for p in consulta.split()]
    coincidencia_encontrada = set()

    # Buscar la palabra exacta o más cercana dentro de los keywords
    for hit in res["hits"]["hits"]:
        kws = hit["_source"].get("keywords", [])
        if isinstance(kws, str):
            kws = [k.strip().lower() for k in kws.split(',') if k.strip()]

        # Buscar coincidencia palabra a palabra
        for palabra in palabras_consulta:
            if palabra in kws:
                coincidencia_encontrada.add(palabra) 
                

    if coincidencia_encontrada:
        print(f"🔎 Encontrados {len(titulos)} resultados para keyword '{consulta}' (coincidencia: {coincidencia_encontrada})")

    return titulos, coincidencia_encontrada
    
async def consulta_titulo_elastic(Elastic_client: AsyncElasticsearch, user_input: str, size: int = 1, idioma: str='esp', index_name: str ='la_oliva'):

    if idioma in ("esp", "ing"):
        index_name = f"{index_name}_{idioma}"
    else:
        raise ValueError("Idioma incorrecto en insercion_datos_ElasticS: usa 'ESP' o 'ING'")

    query = {
    "query": {
        "term": {
            "titulo.raw": user_input
        }
    },
    "size": size
    }
    res = await  Elastic_client.search(index=index_name, body=query)

    print(res)
    if res['hits']['max_score'] is None:
        return  None
    else:
        return res['hits']['hits'][0]['_source']
    
async def insercion_ficha_la_oliva_Elastic(Elastic_client: AsyncElasticsearch,ficha_la_oliva:dict, idioma: str='esp', index_name: str ='la_oliva'):
    
    if idioma in ("esp", "ing"):
        index_name = f"{index_name}_{idioma}"
    else:
        raise ValueError("Idioma incorrecto en insercion_datos_ElasticS: usa 'ESP' o 'ING'")
    
    try:
        await  Elastic_client.index(index=index_name, document=ficha_la_oliva)
        print(f"✅ Ficha de la Oliva insertada en Elastic Search")
    except Exception as e:
        raise RuntimeError(f'Error en la insercion de la ficha de la oliva en Elastic Search {ficha_la_oliva["titulo"]}: {e}')