from API_FastAPI.funciones_datos import ficha_municipio_la_oliva, prepare_bulk_qdrant_elastic, validador_idioma

import pandas as pd

from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models



async def insert_qdrant_data(client, dense_embedding_model, geojson_data: dict, idioma: str, nombre_coleccion: str = 'LA_OLIVA'):
    
    """
    Inserta datos en **Qdrant** a partir de un objeto GeoJSON, generando embeddings 
    vectoriales de los campos textuales más relevantes.

    Esta función recrea (si existe) la colección indicada en Qdrant para el idioma 
    seleccionado e inserta todos los puntos generados mediante la función 
    :func:`prepare_bulk_qdrant_elastic`.  
    Cada punto contiene un payload descriptivo y un conjunto de vectores semánticos 
    para permitir búsquedas por similitud del coseno.

    ---
    Args:
        client (QdrantClient):
            Cliente activo de Qdrant conectado al servicio correspondiente 
            (por ejemplo, `QdrantClient(url="http://localhost:6333")`).
        dense_embedding_model (TextEmbedding):
            Modelo de embeddings utilizado para generar representaciones vectoriales 
            de los textos (por ejemplo, `"sentence-transformers/all-MiniLM-L6-v2"`).
        geojson_data (dict):
            Estructura de datos en formato GeoJSON con las entidades turísticas 
            y sus propiedades enriquecidas (pueblos, playas, eventos, etc.).
        idioma (str, optional):
            Idioma de indexación.  
            Valores válidos: `'esp'`, `'ing'`, `'ale'`, `'fra'`.  
            Por defecto `'esp'`.
        nombre_coleccion (str, optional):
            Nombre base de la colección a crear en Qdrant.  
            Se concatenará con el idioma (por ejemplo, `"LA_OLIVA_esp"`).  
            Por defecto `'LA_OLIVA'`.

    ---
    Raises:
        ValueError:
            Si el código de idioma no es válido.
        RuntimeError:
            Si ocurre un error durante la inserción de los datos o en la 
            generación de embeddings.
    ---
    Notas:
        - La colección se recrea en cada ejecución para garantizar la consistencia de datos.
        - Los campos vectorizados son: `titulo`, `resumen_informativo`, `historia`, 
          `oferta_gastronomica` y `origen_geologico`.
    """

    
    idioma = validador_idioma(idioma)

    nombre_coleccion = f"{nombre_coleccion}_{idioma}"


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
                                                   dense_embedding_model=dense_embedding_model,
                                                   idioma=idioma)

    # Insercion de datos en batch
    try:
        client.upsert(collection_name=nombre_coleccion, points=qdrant_points)
    except Exception as e:
        raise RuntimeError(f'Error en la la insercion de datos en Qdrant: {e}')

async def consulta_qdrant_embedding(qdrant_client:QdrantClient, query_embedding, idioma: str, nombre_coleccion="LA_OLIVA"):

    """
    Realiza una consulta por similitud de **embeddings** en una colección de **Qdrant** 
    y devuelve el resultado más relevante junto con su puntuación de similitud.

    La función consulta varios campos vectoriales de la colección (por ejemplo, 
    ``historia``, ``oferta_gastronomica``, ``origen_geologico``, ``resumen_informativo`` y ``titulo``)
    utilizando el vector de consulta proporcionado, y selecciona el documento con la mayor 
    puntuación de similitud (*score*).

    :param qdrant_client:
        Cliente de Qdrant configurado para conectarse a la base vectorial.  
        Debe ser una instancia de :class:`qdrant_client.QdrantClient`.
    :type qdrant_client: QdrantClient

    :param query_embedding:
        Vector de embedding de la consulta del usuario.  
        Debe ser un iterable numérico (por ejemplo, ``list[float]`` o ``numpy.ndarray``) 
        con la misma dimensión que los embeddings almacenados.
    :type query_embedding: list[float] | np.ndarray

    :param nombre_coleccion:
        Nombre de la colección en Qdrant donde se realiza la búsqueda.  
        Por defecto usa la colección en español: ``"LA_OLIVA_esp"``.
    :type nombre_coleccion: str, optional
    :default: "LA_OLIVA_esp"

    :returns:
        Una tupla que contiene:
          - **candidato** (*qdrant_client.models.ScoredPoint*) – punto más similar encontrado.  
          - **candidato_score** (*float*) – puntuación de similitud asociada al punto.

        Si no se encuentran resultados, ambos valores serán ``None`` y ``0.0`` respectivamente.
    :rtype: tuple[qdrant_client.models.ScoredPoint | None, float]

    :example:

        >>> candidato, score = await consulta_qdrant_embedding(
        ...     qdrant_client=qdrant,
        ...     query_embedding=[0.12, -0.43, 0.87, ...],
        ...     nombre_coleccion="LA_OLIVA_esp"
        ... )
        >>> print(candidato.payload["titulo"], score)
        'Playa del Moro', 0.9123
    """
    idioma = validador_idioma(idioma)

    nombre_coleccion = f"{nombre_coleccion}_{idioma}"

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

async def extraer_categorias_y_titulos(client, nombre_coleccion="LA_OLIVA_esp") -> dict: # TODO

    # PENDIENTE DE SABER SI SE USAR O NO YA QUE AL FINAL NO SE USA EN LA FICHA DE LA OLIVA DE FORMA DINAMICA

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

async def insercion_ficha_la_oliva_Qdrant(client, idioma:str, nombre_coleccion:str = 'LA_OLIVA')-> dict:

    """
    Inserta la ficha informativa del municipio **La Oliva** en una colección de **Qdrant**.

    Esta función genera los *embeddings densos* de varios campos textuales de la ficha 
    (por ejemplo, ``titulo``, ``historia``, ``resumen_informativo``, 
    ``oferta_gastronomica``) usando el modelo ``sentence-transformers/all-MiniLM-L6-v2``.  

    Posteriormente, inserta la ficha como un punto en la colección de Qdrant, 
    asociando los vectores generados con cada campo textual.  
    Si la inserción es correcta, se muestra un mensaje de confirmación en consola.

    :param client:
        Cliente de Qdrant configurado para comunicarse con la base vectorial.  
        Debe ser una instancia de :class:`qdrant_client.QdrantClient`.
    :type client: QdrantClient

    :param ficha_la_oliva:
        Diccionario con los datos descriptivos de la ficha del municipio de La Oliva.  
        Debe incluir al menos los campos:
        ``globalid``, ``titulo``, ``historia``, ``resumen_informativo`` 
        y ``oferta_gastronomica``.
    :type ficha_la_oliva: dict

    :param idioma:
        Idioma de la ficha a insertar. Validado mediante :func:`validador_idioma`.  
        El nombre final de la colección se genera concatenando el idioma, 
        por ejemplo: ``'LA_OLIVA_esp'`` o ``'LA_OLIVA_ing'``.
    :type idioma: str

    :param nombre_coleccion:
        Nombre base de la colección en Qdrant.  
        Se concatenará con el idioma para formar el nombre final de la colección.
    :type nombre_coleccion: str, optional
    :default: 'LA_OLIVA'

    :raises RuntimeError:
        - Si ocurre un error durante la generación de los embeddings.  
        - Si falla la inserción de los datos en Qdrant.

    :returns:
        No devuelve ningún valor útil (``None`` implícito).  
        Inserta la ficha directamente en la colección Qdrant 
        y muestra un mensaje de éxito en consola.
    :rtype: dict

    :example:

        >>> ficha = {
        ...     "globalid": "12345",
        ...     "titulo": "Municipio de La Oliva",
        ...     "historia": "La Oliva tiene una larga tradición agrícola...",
        ...     "resumen_informativo": "Localidad situada al norte de Fuerteventura...",
        ...     "oferta_gastronomica": "Excelentes platos locales con productos del mar."
        ... }
        >>> await insercion_ficha_la_oliva_Qdrant(
        ...     client=qdrant_client,
        ...     ficha_la_oliva=ficha,
        ...     idioma="esp"
        ... )
        ✅ Ficha de la Oliva insertada en Qdrant
    """

    idioma = validador_idioma(idioma)

    # Ficha en funcion del idioma
    ficha_la_oliva = await ficha_municipio_la_oliva(idioma=idioma)

    nombre_coleccion = f"{nombre_coleccion}_{idioma}"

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

