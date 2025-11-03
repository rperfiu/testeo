from API_FastAPI.funciones_datos import ficha_municipio_la_oliva, limpiar_signos, prepare_bulk_qdrant_elastic, validador_idioma

from elasticsearch.helpers import async_bulk, BulkIndexError
from elasticsearch import AsyncElasticsearch

async def insercion_datos_ElasticS(es_client: AsyncElasticsearch, geojson_data: dict, idioma: str, index_name: str ='la_oliva'):

    """
    Inserta datos en **Elasticsearch** de forma asíncrona a partir de un objeto GeoJSON.

    Esta función crea (o recrea) un índice en Elasticsearch con un *mapping* predefinido
    y utiliza la función :func:`prepare_bulk_qdrant_elastic` para generar las acciones *bulk*
    de inserción.  

    Se eliminan índices existentes con el mismo nombre para evitar duplicados y se ejecuta
    la operación de carga masiva mediante :func:`async_bulk`.

    :param es_client:
        Cliente asíncrono de Elasticsearch.  
        Debe ser una instancia de :class:`elasticsearch.AsyncElasticsearch`.

    :type es_client: AsyncElasticsearch

    :param geojson_data:
        Estructura de datos en formato GeoJSON (diccionario de Python) que contiene las
        entidades geográficas a indexar en Elasticsearch.  
        Puede incluir diferentes tipos de entidades según el idioma.

    :type geojson_data: dict

    :param idioma:
        Idioma del conjunto de datos a indexar.  
        Se valida mediante :func:`validador_idioma`, aceptando únicamente los valores:
        ``'esp'`` (español) o ``'ing'`` (inglés).

    :type idioma: str

    :param index_name:
        Nombre base del índice a crear en Elasticsearch.  
        Se concatenará con el idioma, por ejemplo: ``la_oliva_esp`` o ``la_oliva_ing``.

    :type index_name: str, optional
    :default: 'la_oliva'

    :raises RuntimeError:
        - Si ocurre un error durante la creación del índice o en el *mapping* de Elasticsearch.
        - Si se produce un fallo en la preparación de las acciones *bulk*.

    :raises BulkIndexError:
        Si ocurre un error durante la inserción masiva (*bulk indexing*).

    :returns:
        No devuelve ningún valor.  
        Imprime en consola el número de documentos indexados correctamente y los errores
        detectados (si los hubiera).

    :rtype: None

    :example:

        >>> from elasticsearch import AsyncElasticsearch
        >>> es_client = AsyncElasticsearch("http://localhost:9200")
        >>> await insercion_datos_ElasticS(
        ...     es_client,
        ...     geojson_data=geojson_dict,
        ...     idioma='esp',
        ...     index_name='la_oliva'
        ... )
        ✅ Indexados: 250, ❌ Errores: 0
    """

    idioma = validador_idioma(idioma)

    index_name = f"{index_name}_{idioma}"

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
    
    _ , elastic_actions = prepare_bulk_qdrant_elastic(geojson_data, db='elastic', idioma=idioma)
    
    try:
        success, errors = await async_bulk(es_client, elastic_actions, raise_on_error=False)
        print(f"✅ Indexados: {success}, ❌ Errores: {len(errors)}")
        if errors:
            for e in errors[:5]:  # muestra los primeros 5 errores
                print("Error:", e)
    except BulkIndexError as e:
        print("BulkIndexError:", e.errors)

async def deteccion_categoria_ElasticS(user_input: str, idioma: str):
    """
    Detecta la categoría general mencionada en una consulta del usuario, 
    comparando las palabras con un conjunto de términos definidos por idioma.

    La función identifica si la consulta está relacionada con alguna de las 
    categorías generales utilizadas en Elasticsearch: **playa**, **natural**, 
    **pueblo**, **arq** (arquitectura) o **evento**.  

    La detección se basa en coincidencias palabra por palabra, tras limpiar 
    el texto de signos y pasarlo a minúsculas. El idioma determina qué 
    vocabulario se emplea para la comparación.

    :param user_input:
        Texto de la consulta del usuario (por ejemplo: ``"quiero visitar playas"``).
    :type user_input: str

    :param idioma:
        Idioma de la consulta, validado mediante :func:`validador_idioma`.  
        Valores aceptados:
          - ``'esp'`` – español  
          - ``'ing'`` – inglés  
          - ``'fra'`` – francés  
          - ``'ale'`` – alemán  
    :type idioma: str

    :returns:
        Código corto de la categoría detectada o ``None`` si no se detecta ninguna.  
        Las categorías posibles son:
          - ``'playa'``   → zonas de playa o costa  
          - ``'natural'`` → parques, miradores, parajes naturales  
          - ``'pueblo'``  → pueblos, asentamientos o ciudades  
          - ``'arq'``     → monumentos, museos, castillos o edificios  
          - ``'evento'``  → eventos, ferias, fiestas o festivales  
    :rtype: str | None

    :example:

        >>> await deteccion_categoria_ElasticS("quiero ver playas bonitas", "esp")
        'playa'
        >>> await deteccion_categoria_ElasticS("famous castles in england", "ing")
        'arq'
        >>> await deteccion_categoria_ElasticS("festivals en juillet", "fra")
        'evento'
        >>> await deteccion_categoria_ElasticS("ich liebe strände", "ale")
        'playa'
    """

    idioma = validador_idioma(idioma)
    # 🔹 Limpieza del texto
    texto = limpiar_signos(user_input.lower())
    palabras = texto.split()

    categorias_idioma = {
                "esp": {
                    "playa": {"playa","playas"},
                    "natural": {"parque", "parques","mirador", "miradores", "parajes", "naturaleza"},
                    "pueblo": {"pueblos", "asentamientos", "ciudades"},
                    "arq": {"monumentos", "museos", "castillos", "edificios"},
                    "evento": {"eventos", "fiestas", "ferias", "festivales"},
                },
                
                "ing": {
                    "playa": {"beaches"},
                    "natural": {"parks", "viewpoints", "landscapes", "nature"},
                    "pueblo": {"villages", "settlements", "cities"},
                    "arq": {"monuments", "museums", "castles", "buildings"},
                    "evento": {"events", "festivals", "fairs", "parties"},
                },

                "fra": {
                    "playa": {"plages"},
                    "natural": {"parcs", "belvédères", "paysages", "nature"},
                    "pueblo": {"villages", "communes", "villes"},
                    "arq": {"monuments", "musées", "châteaux", "bâtiments"},
                    "evento": {"événements", "fêtes", "foires", "festivals"},
                },

                "ale": {
                    "playa": {"strände"},
                    "natural": {"parks", "aussichtspunkte", "landschaften", "natur"},
                    "pueblo": {"dörfer", "siedlungen", "städte"},
                    "arq": {"denkmäler", "museen", "schlösser", "gebäude"},
                    "evento": {"veranstaltungen", "feste", "messen", "festivals"},
                },
            }
    vocab = categorias_idioma.get(idioma, {})
    # 🔍 Buscamos coincidencias palabra por palabra
    for palabra in palabras:
        for categoria, kws in vocab.items():
            # tolera coincidencias parciales como "pueblo" dentro de "pueblos"
            if any(palabra.startswith(k) for k in kws):
                print(f"✅ Categoria '{categoria}' detectada por palabra '{palabra}'")
                return categoria

    return None

async def busqueda_por_consulta_ElasticS(Elastic_client: AsyncElasticsearch, user_input: str, idioma: str, categoria_encontrada=None, umbral_score=11, index_name: str ='la_oliva'):

    """
    Realiza una búsqueda semántica en **Elasticsearch** a partir de una consulta de texto.

    La función construye y ejecuta una consulta *multi_match* sobre varios campos relevantes 
    (por ejemplo, ``titulo``, ``keywords``, ``historia``), ajustando el peso (*boost*) de 
    cada uno para priorizar la relevancia de los resultados.

    Si se detecta una categoría específica mediante :func:`deteccion_categoria_ElasticS`, 
    se aplica un filtro adicional para limitar los resultados a esa categoría.  

    Además, los resultados se filtran por un umbral mínimo de *score* para descartar 
    coincidencias poco relevantes. Este umbral es configurable mediante el parámetro ``umbral_score``.

    :param Elastic_client:
        Cliente asíncrono de Elasticsearch.
        Debe ser una instancia de :class:`elasticsearch.AsyncElasticsearch`.

    :type Elastic_client: AsyncElasticsearch

    :param user_input:
        Texto de la consulta del usuario (por ejemplo: ``"castillos antiguos"``).
    :type user_input: str

    :param idioma:
        Idioma de búsqueda, validado mediante :func:`validador_idioma`.  
        Se usa para seleccionar el índice correspondiente (por ejemplo, ``la_oliva_esp``).
        Valores válidos: ``'esp'``, ``'ing'``, ``'fra'``, ``'ale'``.
    :type idioma: str

    :param categoria_encontrada:
        Categoría detectada (opcional) devuelta por :func:`deteccion_categoria_ElasticS`.  
        Si se proporciona, se añade como filtro ``term`` sobre el campo ``categoria``.
    :type categoria_encontrada: str, optional
    :default: None

    :param umbral_score:
        Valor mínimo de relevancia (*_score*) requerido para conservar un resultado.  
        Los documentos con puntuaciones inferiores serán descartados.
    :type umbral_score: int | float, optional
    :default: 11

    :param index_name:
        Nombre base del índice a consultar.  
        Se concatenará con el idioma (por ejemplo: ``'la_oliva_esp'``).
    :type index_name: str, optional
    :default: 'la_oliva'

    :returns:
        Respuesta completa del cliente de Elasticsearch, con los resultados filtrados 
        por ``_score`` ≥ ``umbral_score``.  
        La estructura de retorno sigue el formato estándar de ``search()``:
        
        .. code-block:: python

            {
                "hits": {
                    "total": {...},
                    "hits": [
                        {
                            "_id": "...",
                            "_score": 12.7,
                            "_source": {...}
                        },
                        ...
                    ]
                }
            }

    :rtype: dict

    :example:

        >>> res = await busqueda_por_consulta_ElasticS(
        ...     Elastic_client=es_client,
        ...     user_input="museos de historia",
        ...     idioma="esp",
        ...     categoria_encontrada="arq"
        ... )
        >>> len(res["hits"]["hits"])
        5
    """
    
    idioma = validador_idioma(idioma)
    
    index_name = f"{index_name}_{idioma}"
    
    fields = ["titulo^6", 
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

async def busqueda_por_categoria_elastic(Elastic_client: AsyncElasticsearch, categoria_encontrada, idioma: str, index_name: str ='la_oliva'):
    """
    Realiza una búsqueda simple en **Elasticsearch** filtrando por una categoría específica.

    La función ejecuta una consulta ``term`` sobre el campo ``categoria.raw`` para obtener 
    todos los documentos pertenecientes a una categoría concreta dentro del índice 
    correspondiente al idioma indicado.  

    Devuelve una lista con los títulos de los documentos encontrados y muestra por 
    consola el número total de coincidencias.

    :param Elastic_client:
        Cliente asíncrono de Elasticsearch.  
        Debe ser una instancia de :class:`elasticsearch.AsyncElasticsearch`.
    :type Elastic_client: AsyncElasticsearch

    :param categoria_encontrada:
        Nombre de la categoría a buscar (por ejemplo: ``'playa'``, ``'pueblo'`` o ``'arq'``).  
        Este valor debe coincidir con los valores almacenados en el campo ``categoria.raw``.
    :type categoria_encontrada: str

    :param idioma:
        Idioma del índice donde se realizará la búsqueda.  
        Validado mediante :func:`validador_idioma`.  
        Valores aceptados: ``'esp'``, ``'ing'``, ``'fra'``, ``'ale'``.
    :type idioma: str

    :param index_name:
        Nombre base del índice a consultar.  
        Se concatenará con el idioma (por ejemplo: ``'la_oliva_esp'``).
    :type index_name: str, optional
    :default: 'la_oliva'

    :raises ValueError:
        Si no se proporciona una categoría válida en ``categoria_encontrada``.

    :returns:
        Lista de títulos (``titulo``) de los documentos pertenecientes a la categoría solicitada.  
        Si no se encuentran resultados, devuelve una lista vacía.
    :rtype: list[str]

    :example:

        >>> res = await busqueda_por_categoria_elastic(
        ...     Elastic_client=es_client,
        ...     categoria_encontrada="playa",
        ...     idioma="esp"
        ... )
        ✅ Encontrados 15 resultados en la categoría 'playa'
        >>> res[:3]
        ['Playa del Pozo', 'Playa de Corralejo', 'Playa del Moro']
    """

    idioma = validador_idioma(idioma)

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
    Realiza una búsqueda en **Elasticsearch** basada en coincidencias dentro del campo ``keywords``.

    La función busca documentos cuyo campo ``keywords`` contenga términos similares a la 
    consulta del usuario, utilizando búsqueda difusa (*fuzzy search*).  
    Devuelve una lista de títulos de los documentos coincidentes y el conjunto de palabras 
    clave que coincidieron exactamente con la consulta.

    :param Elastic_client:
        Cliente asíncrono de Elasticsearch.  
        Debe ser una instancia de :class:`elasticsearch.AsyncElasticsearch`.

    :type Elastic_client: AsyncElasticsearch

    :param consulta:
        Texto o palabra clave que se desea buscar dentro del campo ``keywords``.  
        Se permite búsqueda difusa (``fuzziness='AUTO'``) para tolerar pequeñas variaciones.
    :type consulta: str

    :param idioma:
        Idioma del índice a consultar, validado mediante :func:`validador_idioma`.  
        Valores aceptados: ``'esp'``, ``'ing'``, ``'fra'``, ``'ale'``.  
        El nombre del índice se genera concatenando el idioma (por ejemplo, ``la_oliva_esp``).
    :type idioma: str, optional
    :default: 'esp'

    :param index_name:
        Nombre base del índice donde realizar la búsqueda.  
        Se concatenará con el idioma (por ejemplo, ``'la_oliva_esp'``).
    :type index_name: str, optional
    :default: 'la_oliva'

    :returns:
        Una tupla con dos elementos:

          - **titulos** (*list[str]*) – lista de títulos de los documentos coincidentes.  
          - **coincidencia_encontrada** (*set[str]*) – conjunto de palabras clave del campo 
            ``keywords`` que coinciden exactamente con las palabras de la consulta.

        Si no se encuentran coincidencias exactas, el conjunto devuelto estará vacío.
    :rtype: tuple[list[str], set[str]]

    :example:

        >>> titulos, coincidencias = await busqueda_por_keyword_ElasticS(
        ...     Elastic_client=es_client,
        ...     consulta="surf",
        ...     idioma="esp"
        ... )
        🔎 Encontrados 8 resultados para keyword 'surf' (coincidencia: {'surf'})
        >>> titulos[:3]
        ['Playa del Moro', 'Playa del Castillo', 'Escuela de Surf Corralejo']
    """

    idioma = validador_idioma(idioma)
    
    index_name = f"{index_name}_{idioma}"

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
        coincidencia_encontrada = sorted(list(coincidencia_encontrada))
    else:
        coincidencia_encontrada
                

    if coincidencia_encontrada:
        print(f"🔎 Encontrados {len(titulos)} resultados para keyword '{consulta}' (coincidencia: {coincidencia_encontrada})")

    return titulos, coincidencia_encontrada
    
async def consulta_titulo_elastic(Elastic_client: AsyncElasticsearch, user_input: str, idioma: str, size: int = 1,  index_name: str ='la_oliva'):

    """
    Realiza una consulta exacta en **Elasticsearch** sobre el campo ``titulo.raw``.

    La función busca documentos cuyo título coincida exactamente con el texto proporcionado
    por el usuario. Se utiliza el campo ``titulo.raw`` (tipo ``keyword``) para garantizar una
    coincidencia literal, sin análisis ni tokenización.  

    Devuelve el documento completo (``_source``) del primer resultado encontrado o ``None``
    si no hay coincidencias.

    :param Elastic_client:
        Cliente asíncrono de Elasticsearch.  
        Debe ser una instancia de :class:`elasticsearch.AsyncElasticsearch`.

    :type Elastic_client: AsyncElasticsearch

    :param user_input:
        Texto exacto del título que se desea buscar.  
        La comparación se realiza sin análisis de texto, por lo que debe coincidir
        exactamente con el valor indexado en ``titulo.raw``.
    :type user_input: str

    :param size:
        Número máximo de resultados a recuperar (por defecto 1).  
        Solo se devuelve el primero en caso de múltiples coincidencias.
    :type size: int, optional
    :default: 1

    :param idioma:
        Idioma del índice a consultar, validado mediante :func:`validador_idioma`.  
        Valores aceptados: ``'esp'``, ``'ing'``, ``'fra'``, ``'ale'``.  
        El nombre del índice final se genera concatenando el idioma 
        (por ejemplo, ``'la_oliva_esp'``).
    :type idioma: str, optional

    :param index_name:
        Nombre base del índice a consultar.  
        Se concatenará con el idioma (por ejemplo, ``'la_oliva_esp'``).
    :type index_name: str, optional
    :default: 'la_oliva'

    :returns:
        Documento completo del primer resultado coincidente o ``None`` si no se encontró 
        ningún título exacto.

        El resultado es un diccionario equivalente a ``_source`` del documento:

        .. code-block:: python

            {
                "titulo": "Playa del Moro",
                "categoria": "playa",
                "resumen_informativo": "...",
                ...
            }

    :rtype: dict | None

    :example:

        >>> res = await consulta_titulo_elastic(
        ...     Elastic_client=es_client,
        ...     user_input="Playa del Moro",
        ...     idioma="esp"
        ... )
        >>> res["categoria"]
        'playa'
    """

    idioma = validador_idioma(idioma)
    
    index_name = f"{index_name}_{idioma}"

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
    
async def insercion_ficha_la_oliva_Elastic(Elastic_client: AsyncElasticsearch, idioma: str, index_name: str ='la_oliva'):

    """
    Inserta la ficha informativa del municipio **La Oliva** en un índice de Elasticsearch.

    Esta función genera la ficha del municipio según el idioma especificado 
    mediante :func:`ficha_municipio_la_oliva` y la indexa en Elasticsearch.  
    Si la inserción es exitosa, se muestra un mensaje de confirmación en consola.  

    En caso de error durante la operación de indexación, se lanza una excepción 
    con información detallada del problema.

    :param Elastic_client:
        Cliente asíncrono de Elasticsearch.  
        Debe ser una instancia de :class:`elasticsearch.AsyncElasticsearch`.
    :type Elastic_client: AsyncElasticsearch

    :param idioma:
        Idioma de la ficha a insertar, validado mediante :func:`validador_idioma`.  
        El índice final se genera concatenando el idioma, por ejemplo:  
        ``'la_oliva_esp'`` o ``'la_oliva_ing'``.
    :type idioma: str

    :param index_name:
        Nombre base del índice donde se almacenará la ficha.  
        Se concatenará con el idioma.
    :type index_name: str, optional
    :default: 'la_oliva'

    :raises RuntimeError:
        Si ocurre un error durante la inserción de la ficha en Elasticsearch.

    :returns:
        No devuelve ningún valor.  
        Inserta la ficha del municipio directamente en el índice y muestra un mensaje
        de éxito en consola.
    :rtype: None

    :example:

        >>> await insercion_ficha_la_oliva_Elastic(
        ...     Elastic_client=es_client,
        ...     idioma="esp"
        ... )
        ✅ Ficha de la Oliva insertada en Elastic Search en el idioma esp
    """

    idioma = validador_idioma(idioma)

    index_name = f"{index_name}_{idioma}"

    # Ficha en funcion del idioma
    ficha_la_oliva = await ficha_municipio_la_oliva(idioma=idioma)
    
    try:
        await  Elastic_client.index(index=index_name, document=ficha_la_oliva)
        print(f"✅ Ficha de la Oliva insertada en Elastic Search en el idioma {idioma}")
    except Exception as e:
        raise RuntimeError(f'Error en la insercion de la ficha de la oliva en Elastic Search {ficha_la_oliva["titulo"]}: {e}')