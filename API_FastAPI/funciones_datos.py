import pandas as pd
import json
import os
import uuid
import numpy as np
import math
import regex
import copy

from qdrant_client import  models

from fastembed import TextEmbedding


def excel_to_geojson(path_excel: str, path_geojson: str):
    """
    Extrae los datos de un archivo Excel y los inserta en un archivo GeoJSON existente, 
    actualizando las propiedades de cada elemento geográfico con información adicional 
    proveniente de distintas hojas del Excel (pueblos, playas, eventos, arquitectura y 
    parajes naturales).

    La función asume que las hojas del Excel contienen datos estructurados con nombres 
    de columnas coherentes (por ejemplo, ``nombre``, ``resumen_informativo``, ``historia``, 
    ``parking``, etc.) y que el GeoJSON de entrada posee una clave ``denominacion`` en 
    las propiedades de cada feature.

    :param path_excel: 
        Ruta al archivo Excel (.xlsx) que contiene las distintas hojas con la información 
        a integrar. Debe incluir las siguientes hojas: 
        ``Pueblos``, ``Playas``, ``Eventos``, ``Arquitectura`` y ``Paraje Natural``.
    :type path_excel: str

    :param path_geojson: 
        Ruta al archivo GeoJSON (.geojson) donde se integrará la información procedente 
        del Excel.
    :type path_geojson: str

    :returns: 
        Objeto Python con la estructura GeoJSON modificada (diccionario con claves 
        ``type`` y ``features``). No escribe el resultado en disco; la escritura debe 
        realizarse fuera de la función.
    :rtype: dict

    :raises FileNotFoundError:
        Si alguno de los archivos especificados no existe.

    :raises KeyError:
        Si faltan columnas esperadas en las hojas del Excel o claves en el GeoJSON.

    :note: 
        Los elementos cuya categoría sea ``'alo'`` se eliminan del GeoJSON, ya que 
        se manejarán desde el mapa web.

    :example:

        >>> result = excel_to_geojson("datos_turisticos.xlsx", "mapa.geojson")
        >>> with open("mapa_actualizado.geojson", "w", encoding="utf-8") as f:
        ...     json.dump(result, f, ensure_ascii=False, indent=2)

    """
    # Inicializacion del Geojson a retornar

    geojson_data_idiomas = {}

    # Extraccion de datos del Geojson en donde encontramos las fichas.
    if os.path.exists(path_geojson):
        with open(path_geojson, 'r', encoding='utf-8') as f:
            geojson_data =  json.load(f)

    # Idioma
    idiomas_target = ["esp", "ing","ale", "fra"]

    for idioma in idiomas_target: 

        # Creacion de la copia para que geojson no se sobreescriba
        geojson_copy = copy.deepcopy(geojson_data)

        pueblos = pd.read_excel(path_excel, sheet_name=f'Pueblos_{idioma}').replace([np.nan, np.inf, -np.inf], None)
        playas = pd.read_excel(path_excel, sheet_name=f'Playas_{idioma}').replace([np.nan, np.inf, -np.inf], None)
        eventos = pd.read_excel(path_excel, sheet_name=f'Eventos_{idioma}').replace([np.nan, np.inf, -np.inf], None)
        arquitectura = pd.read_excel(path_excel, sheet_name=f'Arquitectura_{idioma}').replace([np.nan, np.inf, -np.inf], None)
        parajes = pd.read_excel(path_excel, sheet_name=f'Paraje Natural_{idioma}').replace([np.nan, np.inf, -np.inf], None)

    
        for element in geojson_copy['features']:
            # Pueblos
            if element['properties']['denominacion'] in list(pueblos['nombre']):
                # Insercion resumen_informativo
                element['properties']['resumen_informativo'] = pueblos.loc[pueblos['nombre'] == element['properties']['denominacion'], 'resumen_informativo'].iloc[0]
                # Insercion historia
                element['properties']['historia'] = pueblos.loc[pueblos['nombre'] == element['properties']['denominacion'], 'historia'].iloc[0]
                # Insercion oferta_gastronomica
                element['properties']['oferta_gastronomica'] = pueblos.loc[pueblos['nombre'] == element['properties']['denominacion'], 'oferta_gastronomica'].iloc[0]
                # Insercion keywords
                element['properties']['keywords'] = pueblos.loc[pueblos['nombre'] == element['properties']['denominacion'], 'keywords'].iloc[0]
                # Insercion recomendaciones
                element['properties']['recomendaciones'] = pueblos.loc[pueblos['nombre'] == element['properties']['denominacion'], 'recomendaciones'].iloc[0]
                
                # Insercion informacion turistica
                element['properties']['informacion_turistica'] = f'Explore la oferta turistica de {element["properties"]["denominacion"]} visitando el mapa de nuestra web: LINK_POR_PUEBLO'

                # ---- Listas de elementos para emplear en el objeto cacheado ----

                # Playas dentro del pueblo
                element['properties']['playas_lst'] = playas[playas['pueblo']== element['properties']['denominacion']]['nombre'].tolist()
                # Eventos dentro del pueblo
                element['properties']['eventos_lst'] = eventos[eventos['pueblo']== element['properties']['denominacion']]['nombre'].tolist()
                # Arquitectura dentro del pueblo
                element['properties']['arquitectura_lst'] = arquitectura[arquitectura['pueblo']== element['properties']['denominacion']]['nombre'].tolist()
                # Paraje Natural dentro del pueblo
                element['properties']['parajes_lst'] = parajes[parajes['pueblo']== element['properties']['denominacion']]['nombre'].tolist()
            # Playas
            elif element['properties']['denominacion'] in list(playas['nombre']):
                # Insercion resumen_informativo
                element['properties']['resumen_informativo'] = playas.loc[playas['nombre'] == element['properties']['denominacion'], 'resumen_informativo'].iloc[0]
                # Insercion Duchas
                element['properties']['duchas'] = playas.loc[playas['nombre'] == element['properties']['denominacion'], 'duchas'].iloc[0]
                # Insercion restauracion_en_la_playa
                element['properties']['restauracion_en_la_playa'] = playas.loc[playas['nombre'] == element['properties']['denominacion'], 'restauracion_en_la_playa'].iloc[0]
                # Insercion parking
                element['properties']['parking'] = playas.loc[playas['nombre'] == element['properties']['denominacion'], 'parking'].iloc[0]
                # Insercion descripcion_parking
                element['properties']['descripcion_parking'] = playas.loc[playas['nombre'] == element['properties']['denominacion'], 'descripcion_parking'].iloc[0]
                # Insercion accesible_minusvalidos
                element['properties']['accesible_minusvalidos'] = playas.loc[playas['nombre'] == element['properties']['denominacion'], 'accesible_minusvalidos'].iloc[0]
                # Insercion playa_piedra
                element['properties']['playa_piedra'] = playas.loc[playas['nombre'] == element['properties']['denominacion'], 'playa_piedra'].iloc[0]
                # Insercion peligrosidad_playa
                element['properties']['peligrosidad_playa'] = playas.loc[playas['nombre'] == element['properties']['denominacion'], 'peligrosidad_playa'].iloc[0]
                # Insercion keywords
                element['properties']['keywords'] = playas.loc[playas['nombre'] == element['properties']['denominacion'], 'keywords'].iloc[0]
            # Eventos
            elif element['properties']['denominacion'] in list(eventos['nombre']):
                # Insercion resumen_informativo
                element['properties']['resumen_informativo'] = eventos.loc[eventos['nombre'] == element['properties']['denominacion'], 'resumen_informativo'].iloc[0]
                # Insercion historia
                element['properties']['historia'] = eventos.loc[eventos['nombre'] == element['properties']['denominacion'], 'historia'].iloc[0]
                # Insercion parking
                element['properties']['parking'] = eventos.loc[eventos['nombre'] == element['properties']['denominacion'], 'parking'].iloc[0]
                # Insercion descripcion_parking
                element['properties']['descripcion_parking'] = eventos.loc[eventos['nombre'] == element['properties']['denominacion'], 'descripcion_parking'].iloc[0]
                # Insercion precio_entrada
                element['properties']['precio_entrada'] = eventos.loc[eventos['nombre'] == element['properties']['denominacion'], 'precio_entrada'].iloc[0]
                # Insercion web
                element['properties']['web'] = eventos.loc[eventos['nombre'] == element['properties']['denominacion'], 'web'].iloc[0]
                # Insercion mes
                element['properties']['mes'] = eventos.loc[eventos['nombre'] == element['properties']['denominacion'], 'mes'].iloc[0]
                # Insercion keywords
                element['properties']['keywords'] = eventos.loc[eventos['nombre'] == element['properties']['denominacion'], 'keywords'].iloc[0]
                # Insercion keywords
                element['properties']['horario'] = eventos.loc[eventos['nombre'] == element['properties']['denominacion'], 'horario'].iloc[0]
            # Arquitectura
            elif element['properties']['denominacion'] in list(arquitectura['nombre']):
                # Insercion resumen_informativo
                element['properties']['resumen_informativo'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'resumen_informativo'].iloc[0]
                # Insercion coste_entrada
                element['properties']['precio_entrada'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'precio_entrada'].iloc[0]
                # Insercion horario_cierre
                element['properties']['horario'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'horario'].iloc[0]
                # Insercion historia
                element['properties']['historia'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'historia'].iloc[0]
                # Insercion parking
                element['properties']['parking'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'parking'].iloc[0]
                # Insercion parking_descripcion
                element['properties']['parking_descripcion'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'parking_descripcion'].iloc[0]
                # Insercion keywords
                element['properties']['keywords'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'keywords'].iloc[0]
            # Paraje Natural
            elif element['properties']['denominacion'] in list(parajes['nombre']):
                # Insercion resumen_informativo
                element['properties']['resumen_informativo'] = parajes.loc[parajes['nombre'] == element['properties']['denominacion'], 'resumen_informativo'].iloc[0]
                # Insercion origen_geologico
                element['properties']['origen_geologico'] = parajes.loc[parajes['nombre'] == element['properties']['denominacion'], 'origen_geologico'].iloc[0]
                # Insercion coste_entrada
                element['properties']['precio_entrada'] = parajes.loc[parajes['nombre'] == element['properties']['denominacion'], 'precio_entrada'].iloc[0]
                # Insercion baños
                element['properties']['baños'] = parajes.loc[parajes['nombre'] == element['properties']['denominacion'], 'baños'].iloc[0]
                # Insercion parking
                element['properties']['parking'] = parajes.loc[parajes['nombre'] == element['properties']['denominacion'], 'parking'].iloc[0]
                # Insercion parking_descripcion
                element['properties']['parking_descripcion'] = parajes.loc[parajes['nombre'] == element['properties']['denominacion'], 'parking_descripcion'].iloc[0]
                # Insercion oficina_de_informacion
                element['properties']['oficina_de_informacion'] = parajes.loc[parajes['nombre'] == element['properties']['denominacion'], 'oficina_de_informacion'].iloc[0]
                # Insercion restauracion_dentro_del_paraje
                element['properties']['restauracion_dentro_del_paraje'] = parajes.loc[parajes['nombre'] == element['properties']['denominacion'], 'restauracion_dentro_del_paraje'].iloc[0]
                # Insercion keywords
                element['properties']['keywords'] = parajes.loc[parajes['nombre'] == element['properties']['denominacion'], 'keywords'].iloc[0]

        # Limpieza de alojamientos, se manejaran desde el mapa en la web
        geojson_copy['features'] = [
            f for f in geojson_copy['features']
            if f['properties'].get('categoria') != 'alo'
        ]

        geojson_data_idiomas[idioma] = geojson_copy
    
    return geojson_data_idiomas


def prepare_bulk_qdrant_elastic(geojson: dict, db: str, idioma: str, dense_embedding_model:TextEmbedding=None, index_name: str = 'la_oliva'):

    """
    Prepara los datos de un objeto GeoJSON para su inserción masiva en **Qdrant** o **Elasticsearch**.

    La función toma las características (features) de un GeoJSON, construye un *payload* 
    estandarizado con sus propiedades y genera las estructuras necesarias para realizar 
    inserciones por lotes tanto en Qdrant (con vectores de embeddings) como en Elasticsearch.

    Si se selecciona ``db='qdrant'``, se generan embeddings densos de campos textuales usando 
    el modelo ``dense_embedding_model``.  
    Si se selecciona ``db='elastic'``, se generan las acciones bulk correspondientes para 
    el índice de Elasticsearch.

    :param geojson:
        Estructura de datos en formato GeoJSON (como diccionario de Python) que contiene 
        las entidades geográficas con sus propiedades a indexar.
    :type geojson: dict

    :param db:
        Base de datos de destino. Puede ser:
          - ``'qdrant'``: genera puntos con embeddings.
          - ``'elastic'``: genera acciones bulk para Elasticsearch.
    :type db: str

    :param dense_embedding_model:
        Modelo de embeddings utilizado para vectorizar los campos textuales. 
        Solo es necesario si ``db='qdrant'``.
        Debe implementar un método ``.embed(text: str) -> List[List[float]]``.
    :type dense_embedding_model: TextEmbedding, optional

    :param idioma:
        Idioma de indexación. Solo puede tomar los valores ``'esp'`` (español) o ``'ing'`` (inglés).  
        El valor se usará para nombrar el índice final en Elasticsearch.
    :type idioma: str, optional
    :default: 'esp'

    :param index_name:
        Nombre base del índice a usar en Elasticsearch.  
        Se concatenará con el idioma (por ejemplo, ``'la_oliva_esp'``).
    :type index_name: str, optional
    :default: 'la_oliva'

    :returns:
        Una tupla que contiene:
          - **qdrant_points** (*list[models.PointStruct]*) – lista de puntos listos para insertar en Qdrant.  
          - **elastic_actions** (*list[dict]*) – lista de acciones bulk para Elasticsearch.

        Dependiendo del valor de ``db``, uno de los dos puede estar vacío.
    :rtype: tuple[list, list]

    :raises ValueError:
        - Si ``idioma`` no es 'esp' ni 'ing'.
        - Si ``db`` no es 'qdrant' ni 'elastic'.

    :raises RuntimeError:
        Si ocurre un error durante la generación del *payload* o de los embeddings.

    :example:

        >>> from my_embeddings import MyEmbeddingModel
        >>> model = MyEmbeddingModel()
        >>> qdrant_points, elastic_actions = prepare_bulk_qdrant_elastic(
        ...     geojson_data,
        ...     db='qdrant',
        ...     dense_embedding_model=model,
        ...     idioma='esp'
        ... )
        >>> len(qdrant_points)
        250  # número de elementos listos para insertar

    """

    idioma = validador_idioma(idioma)

    # Nombre de la base de datos
    index_name = f"{index_name}_{idioma}"

    qdrant_points = []
    elastic_actions = []

    for feature in geojson['features']:
        props = feature['properties']
        
        try:
            # ----- Construcción del payload -----
            payload = dict(
                globalid=props.get('globalid', '').replace('{', '').replace('}', ''),
                categoria=props.get('categoria'),
                titulo=props.get('denominacion'),
                enlace_maps=props.get('enlace_maps', 'Sin enlace'),
                resumen_informativo=props.get('resumen_informativo'),
                historia=props.get('historia'),
                keywords=props.get('keywords'),
                parking=props.get('parking'),
                descripcion_parking=props.get('descripcion_parking'),
                precio_entrada=float(props.get('precio_entrada') or 0),
                baños=props.get('baños'),
                oferta_gastronomica=props.get('oferta_gastronomica'),
                recomendaciones=props.get('recomendaciones'),
                duchas= str_to_bool(props.get('duchas')),
                restauracion_en_la_playa= str_to_bool(props.get('restauracion_en_la_playa')),
                accesible_minusvalidos= str_to_bool(props.get('accesible_minusvalidos')),
                playa_piedra=props.get('playa_piedra'),
                peligrosidad_playa=props.get('peligrosidad_playa'),
                web=props.get('web'),
                mes=props.get('mes'),
                origen_geologico=props.get('origen_geologico'),
                oficina_de_informacion=props.get('oficina_de_informacion'),
                restauracion_dentro_del_paraje= str_to_bool(props.get('restauracion_dentro_del_paraje')),
                horario=props.get('horario'),

                playas_lst=list(props.get('playas_lst') or []),
                eventos_lst=list(props.get('eventos_lst') or []),
                arquitectura_lst=list(props.get('arquitectura_lst') or []),
                parajes_lst=list(props.get('parajes_lst') or []),

                informacion_turistica=props.get('informacion_turistica')
            )
            payload = payload = {
                                    k: (None if isinstance(v, float) and math.isnan(v) else v)
                                    for k, v in payload.items()
                                }

        except Exception as e:
            raise RuntimeError(f"Error en la generacion del payload {props.get('denominacion')}: {e}")

        if db == 'qdrant':
            try:
                vectors = {}
                for campo in ["titulo", "resumen_informativo", "historia", "oferta_gastronomica", "origen_geologico"]:
                    if payload.get(campo):
                        vectors[campo] = list(dense_embedding_model.embed(str(payload[campo])))[0]
            except Exception as e:
                raise RuntimeError(f"Error en la generacion de embeddings {props.get('denominacion')}: {e}")

            qdrant_points.append(
                models.PointStruct(
                    id=str(payload["globalid"]),
                    payload=payload,
                    vector=vectors
                )
            )

        elif db == 'elastic':
            elastic_actions.append({
                "_index": index_name,
                "_id": str(payload["globalid"]),
                "_source": payload
            })

        else:
            raise ValueError("db incorrecto: usa 'qdrant' o 'elastic'")

    return qdrant_points, elastic_actions

def logging_consultas(file_path: str, consulta, similitud_coseno: float, RAG_behaviour: str, idioma:str, user_id:str=None):

    """
    Registra consultas de usuario y sus metadatos en un archivo de log en formato Parquet.

    La función guarda un registro estructurado de cada consulta realizada al sistema, 
    incluyendo información sobre el usuario, el tipo de respuesta generada y la 
    similitud obtenida en el proceso de recuperación semántica.  
    Si el archivo especificado no existe, se crea automáticamente. Si ya existe, 
    se añade la nueva entrada al histórico.

    :param file_path:
        Ruta completa del archivo de log en formato ``.parquet``.  
        Si el directorio no existe, será creado automáticamente.
    :type file_path: str

    :param consulta:
        Texto o estructura de la consulta realizada por el usuario.  
        Puede ser una cadena o cualquier tipo convertible a texto.
    :type consulta: Any

    :param similitud_coseno:
        Valor numérico que representa la similitud coseno entre la consulta del usuario 
        y los documentos recuperados por el modelo.
    :type similitud_coseno: float

    :param RAG_behaviour:
        Tipo de comportamiento o respuesta generada por el sistema RAG 
        (*Retrieval-Augmented Generation*).  
        Ejemplos: ``"respuesta_directa"``, ``"respuesta_expandida"``, ``"sin_resultados"``.
    :type RAG_behaviour: str

    :param user_id:
        Identificador único del usuario que realizó la consulta.  
        Si no se proporciona, se almacenará como ``None``.
    :type user_id: str, optional

    :returns:
        No devuelve ningún valor. La función tiene un efecto secundario: 
        escribe (o actualiza) un archivo ``.parquet`` con el registro de consultas.
    :rtype: None

    :raises OSError:
        Si ocurre un error durante la creación del directorio o la escritura del archivo.

    :example:

        >>> logging_consultas(
        ...     file_path="logs/consultas.parquet",
        ...     consulta="¿Cuáles son los mejores pueblos para visitar?",
        ...     similitud_coseno=0.82,
        ...     RAG_behaviour="respuesta_expandida",
        ...     user_id="user_123"
        ... )

    """

    # Crear carpeta si no existe
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    idioma = validador_idioma(idioma)

    log_entry = {
    "timestamp": pd.Timestamp.now(),
    "user_query": consulta,
    "qdrant_score": similitud_coseno,
    "response_type": RAG_behaviour,
    "user_id": str(user_id),
    "idioma": idioma,
    }
    
    # Convertir entrada en DataFrame
    df_new = pd.DataFrame([log_entry])

    if not os.path.exists(file_path):
        # Crear archivo nuevo
        df_new.to_parquet(file_path, engine="pyarrow", index=False)
    else:
        # Leer el existente
        df_old = pd.read_parquet(file_path, engine="pyarrow")
        # Concatenar
        df_all = pd.concat([df_old, df_new], ignore_index=True)
        # Guardar sobrescribiendo (se mantiene todo el histórico)
        df_all.to_parquet(file_path, engine="pyarrow", index=False)

async def ficha_municipio_la_oliva(idioma:str):

    """
    Genera la ficha informativa del municipio de **La Oliva** en diferentes idiomas.

    Esta función asíncrona devuelve un diccionario con información descriptiva, 
    histórica, gastronómica y turística sobre el municipio de **La Oliva** (Fuerteventura), 
    adaptada al idioma solicitado.  
    La información incluye un resumen informativo, historia, oferta gastronómica, 
    recomendaciones de visita y un enlace de Google Maps.

    Los idiomas disponibles son:
    - ``'esp'`` → Español  
    - ``'ing'`` → Inglés  
    - ``'ale'`` → Alemán  
    - ``'fra'`` → Francés  

    :param idioma:
        Código del idioma en el que se desea obtener la ficha informativa.  
        Debe ser uno de: ``'esp'``, ``'ing'``, ``'ale'`` o ``'fra'``.
    :type idioma: str, optional
    :default: 'esp'

    :returns:
        Diccionario con la ficha informativa del municipio, que contiene las siguientes claves:

        - ``categoria`` (*str*): tipo de entidad, por ejemplo, "Municipio".  
        - ``titulo`` (*str*): título o nombre de la ficha.  
        - ``resumen_informativo`` (*str*): descripción general del municipio.  
        - ``historia`` (*str*): resumen histórico.  
        - ``oferta_gastronomica`` (*str*): descripción de la gastronomía local.  
        - ``recomendaciones`` (*str*): sugerencias y lugares de interés.  
        - ``enlace_maps`` (*str*): enlace a Google Maps del municipio.  
        - ``globalid`` (*str*): identificador único generado con ``uuid.uuid4()``.

    :rtype: dict

    :raises ValueError:
        Si el valor de ``idioma`` no es uno de los permitidos (``esp``, ``ing``, ``ale``, ``fra``).

    :example:

        >>> import asyncio
        >>> ficha = asyncio.run(ficha_municipio_la_oliva(idioma='ing'))
        >>> ficha["titulo"]
        'Municipality of La Oliva'
        >>> ficha["categoria"]
        'Municipality'

    :note:
        - La función no realiza llamadas externas ni dependencias de red.  
        - La estructura devuelta puede ser utilizada directamente para indexación 
          en bases de datos o para renderizado en interfaces multilingües.

    """

    idioma = validador_idioma(idioma)

    if idioma == 'esp':

        resumen_informativo = (
        "La Oliva es un municipio situado en el norte de Fuerteventura, provincia de Las Palmas, Canarias, "
        "y es el segundo más extenso de la isla, con 356 km² y unos 28,000 habitantes. "
        "Incluye poblaciones como Corralejo, El Cotillo y la Isla de Lobos, contando con parajes naturales destacados "
        "como el Parque Natural de las Dunas de Corralejo y la Montaña de Tindaya. "
        "Su economía tradicional se basó en la agricultura y ganadería, aunque hoy predominan el turismo y la restauración. "
        "Fue capital insular entre 1834 y 1860 y conserva patrimonio como la Casa de los Coroneles. "
        )

        
        historia = """
        La Oliva surgió tras la conquista de Fuerteventura en 1405, siendo inicialmente un asentamiento agrícola vinculado a los acebuches (olivos silvestres).
        En el siglo XVIII alcanzó importancia militar y política con la llegada de los Coroneles, que fijaron su residencia en la Casa de los Coroneles.
        Fue capital insular de 1834 a 1860, perdiendo luego protagonismo frente a Puerto de Cabras por la caída del sistema señorial y la emigración.
        """

        oferta_gastronomica = """La oferta gastronómica de La Oliva destaca por platos tradicionales como la carne de cabra, el pescado local (vieja, cherne, corvina) y mariscos frescos.
        Se acompaña de papas arrugadas con mojo y queso majorero, símbolo de la isla."""

        recomendaciones = """
        Para una visita a La Oliva, se recomienda comenzar por el casco histórico, donde destacan la Casa de los Coroneles (actualmente cerrada sin fecha de reapertura) y la Iglesia de Nuestra Señora de la Candelaria,
        lugares esenciales para conocer la historia local. También merece la pena visitar el Museo del Grano, ubicado en la Casa de la Cilla, el Centro de Arte Canario y el aljibe del veneno y la redonda.

        Las excursiones al Parque Natural de las Dunas de Corralejo y a la Montaña de Tindaya permiten disfrutar del contacto directo con la naturaleza. 
        
        En El Cotillo, sus playas y el mercado artesanal al atardecer son paradas imprescindibles. Además, la gastronomía local puede disfrutarse en los restaurantes del municipio,
        que ofrecen platos típicos y participan en eventos gastronómicos anuales.        
        """
        ficha_LA_OLIVA = {
                "categoria": "Municipio",
                "titulo": "Municipio de La Oliva",
                "resumen_informativo" : resumen_informativo,
                "historia" : historia,
                "oferta_gastronomica" : oferta_gastronomica,
                "recomendaciones" : recomendaciones,
                "enlace_maps": "https://www.google.com/maps/place/La+Oliva,+Las+Palmas/@28.6098745,-13.9510586,11z",
                "globalid" : str(uuid.uuid4())
                }
    
    elif idioma == 'ing':

        resumen_informativo = (
        "La Oliva is a municipality located in the north of Fuerteventura, in the province of Las Palmas, Canary Islands, "
        "and it is the second largest on the island, with an area of 356 km² and around 28,000 inhabitants. "
        "It includes towns such as Corralejo, El Cotillo, and Lobos Island, and features remarkable natural sites "
        "such as the Corralejo Dunes Natural Park and Mount Tindaya. "
        "Its traditional economy was based on agriculture and livestock farming, although today tourism and hospitality predominate. "
        "It served as the islands capital between 1834 and 1860 and preserves heritage landmarks such as the House of the Colonels."
        )
 
        historia = """
        La Oliva emerged after the conquest of Fuerteventura in 1405, initially as an agricultural settlement linked to wild olive trees (acebuches).
        In the 18th century, it gained military and political importance with the arrival of the Colonels, who established their residence in the House of the Colonels.
        It served as the island's capital from 1834 to 1860, later losing prominence to Puerto de Cabras due to the decline of the feudal system and emigration.
        """

        oferta_gastronomica = """La Oliva's gastronomy stands out for traditional dishes such as goat meat, local fish (parrotfish, wreckfish, croaker), and fresh seafood.
        It is accompanied by wrinkled potatoes with mojo sauce and Majorero cheese, a symbol of the island."""

        recomendaciones = """
        For a visit to La Oliva, it is recommended to start in the historic center, where landmarks such as the House of the Colonels (currently closed with no reopening date) and the Church of Our Lady of Candelaria stand out,
        essential places to learn about local history. It is also worth visiting the Grain Museum, located in the Casa de la Cilla, the Canarian Art Center, and the Aljibe del Veneno and La Redonda sites.

        Excursions to the Corralejo Dunes Natural Park and Mount Tindaya offer the chance to enjoy direct contact with nature.

        In El Cotillo, its beaches and the evening craft market are must-see stops. In addition, local gastronomy can be enjoyed in the municipality's restaurants,
        which offer traditional dishes and take part in annual culinary events.
        """

        ficha_LA_OLIVA = {
                "categoria": "Municipality",
                "titulo": "Municipality of La Oliva",
                "resumen_informativo" : resumen_informativo,
                "historia" : historia,
                "oferta_gastronomica" : oferta_gastronomica,
                "recomendaciones" : recomendaciones,
                "enlace_maps": "https://www.google.com/maps/place/La+Oliva,+Las+Palmas/@28.6098745,-13.9510586,11z",
                "globalid" : str(uuid.uuid4())
                }
        
    elif idioma == 'ale':

        resumen_informativo = (
        "La Oliva ist eine Gemeinde im Norden von Fuerteventura in der Provinz Las Palmas, Kanarische Inseln, "
        "und ist die zweitgrößte der Insel, mit einer Fläche von 356 km² und etwa 28.000 Einwohnern. "
        "Sie umfasst Ortschaften wie Corralejo, El Cotillo und die Insel Lobos und bietet bemerkenswerte Naturlandschaften "
        "wie den Naturpark der Dünen von Corralejo und den Berg Tindaya. "
        "Die traditionelle Wirtschaft basierte auf Landwirtschaft und Viehzucht, während heute Tourismus und Gastronomie vorherrschen. "
        "Sie war zwischen 1834 und 1860 die Inselhauptstadt und bewahrt Kulturerbestätten wie das Haus der Obersten."
        )

        historia = """
        La Oliva entstand nach der Eroberung Fuerteventuras im Jahr 1405, zunächst als landwirtschaftliche Siedlung, die mit wilden Olivenbäumen (Acebuches) verbunden war.
        Im 18. Jahrhundert gewann sie mit der Ankunft der Obersten, die ihren Wohnsitz im Haus der Obersten errichteten, an militärischer und politischer Bedeutung.
        Sie war von 1834 bis 1860 die Hauptstadt der Insel und verlor später an Bedeutung zugunsten von Puerto de Cabras aufgrund des Niedergangs des Feudalsystems und der Auswanderung.
        """

        oferta_gastronomica = """Die Gastronomie von La Oliva zeichnet sich durch traditionelle Gerichte wie Ziegenfleisch, einheimischen Fisch (Papageifisch, Wrackbarsch, Umberfisch) und frische Meeresfrüchte aus.
        Dazu werden Runzelkartoffeln mit Mojo-Soße und Majorero-Käse serviert, ein Symbol der Insel."""

        recomendaciones = """
        Für einen Besuch in La Oliva wird empfohlen, im historischen Zentrum zu beginnen, wo Sehenswürdigkeiten wie das Haus der Obersten (derzeit ohne Wiedereröffnungstermin geschlossen)
        und die Kirche Nuestra Señora de la Candelaria hervorstechen wichtige Orte, um die lokale Geschichte kennenzulernen.
        Ebenfalls sehenswert sind das Getreidemuseum in der Casa de la Cilla, das Kanarische Kunstzentrum sowie der Aljibe del Veneno und La Redonda.

        Ausflüge in den Naturpark der Dünen von Corralejo und zum Berg Tindaya bieten die Möglichkeit, die Natur hautnah zu erleben.

        In El Cotillo sind die Strände und der abendliche Kunsthandwerksmarkt ein Muss. Darüber hinaus kann die lokale Gastronomie in den Restaurants der Gemeinde genossen werden,
        die traditionelle Gerichte anbieten und an jährlichen gastronomischen Veranstaltungen teilnehmen.
        """

        ficha_LA_OLIVA = {
            "categoria": "Gemeinde",
            "titulo": "Gemeinde La Oliva",
            "resumen_informativo": resumen_informativo,
            "historia": historia,
            "oferta_gastronomica": oferta_gastronomica,
            "recomendaciones": recomendaciones,
            "enlace_maps": "https://www.google.com/maps/place/La+Oliva,+Las+Palmas/@28.6098745,-13.9510586,11z",
            "globalid": str(uuid.uuid4())
        }

    elif idioma == 'fra':

        resumen_informativo = (
        "La Oliva est une commune située au nord de Fuerteventura, dans la province de Las Palmas, aux îles Canaries, "
        "et c'est la deuxième plus grande de l'île, avec une superficie de 356 km² et environ 28 000 habitants. "
        "Elle comprend des localités comme Corralejo, El Cotillo et l'île de Lobos, et possède des sites naturels remarquables "
        "tels que le parc naturel des Dunes de Corralejo et la montagne Tindaya. "
        "Son économie traditionnelle reposait sur l'agriculture et l'élevage, bien qu'aujourd'hui le tourisme et la restauration prédominent. "
        "Elle fut la capitale insulaire entre 1834 et 1860 et conserve un patrimoine tel que la Maison des Colonels."
        )

        historia = """
        La Oliva est née après la conquête de Fuerteventura en 1405, initialement comme un établissement agricole lié aux oliviers sauvages (acebuches).
        Au XVIIIe siècle, elle acquit une importance militaire et politique avec l'arrivée des Colonels, qui établirent leur résidence dans la Maison des Colonels.
        Elle fut la capitale de l'île de 1834 à 1860, avant de perdre en importance au profit de Puerto de Cabras, en raison du déclin du système féodal et de l’émigration.
        """

        oferta_gastronomica = """La gastronomie de La Oliva se distingue par des plats traditionnels tels que la viande de chèvre, le poisson local (vieille, cernier, courbine) et les fruits de mer frais.
        Elle s'accompagne de pommes de terre ridées avec sauce mojo et de fromage majorero, symbole de l'île."""

        recomendaciones = """
        Pour visiter La Oliva, il est recommandé de commencer par le centre historique, où se distinguent la Maison des Colonels (actuellement fermée sans date de réouverture)
        et l'église Notre-Dame de la Candelaria, des lieux essentiels pour découvrir l'histoire locale.
        Il vaut également la peine de visiter le Musée du Grain, situé dans la Casa de la Cilla, le Centre d'Art Canarien ainsi que l'Aljibe del Veneno et La Redonda.

        Les excursions vers le parc naturel des Dunes de Corralejo et la montagne Tindaya permettent de profiter d'un contact direct avec la nature.

        À El Cotillo, ses plages et le marché artisanal du soir sont des arrêts incontournables. De plus, la gastronomie locale peut être appréciée dans les restaurants de la commune,
        qui proposent des plats typiques et participent à des événements gastronomiques annuels.
        """

        ficha_LA_OLIVA = {
            "categoria": "Commune",
            "titulo": "Commune de La Oliva",
            "resumen_informativo": resumen_informativo,
            "historia": historia,
            "oferta_gastronomica": oferta_gastronomica,
            "recomendaciones": recomendaciones,
            "enlace_maps": "https://www.google.com/maps/place/La+Oliva,+Las+Palmas/@28.6098745,-13.9510586,11z",
            "globalid": str(uuid.uuid4())
        }


    return ficha_LA_OLIVA

def lista_bullet_points(lista:list):

    """
    Convierte una lista de elementos en una cadena de texto con formato de *bullet points*.

    Cada elemento de la lista se convierte en una línea precedida por un guion ``-``.  
    Si la lista está vacía, devuelve una cadena vacía.

    :param lista:
        Lista de elementos a formatear como puntos de lista.
    :type lista: list

    :returns:
        Cadena de texto con los elementos de la lista separados por saltos de línea, 
        cada uno precedido por un guion.
    :rtype: str

    :raises TypeError:
        Si el argumento proporcionado no es una lista.

    :example:

        >>> lista_bullet_points(["Corralejo", "El Cotillo", "La Oliva"])
        '- Corralejo\\n- El Cotillo\\n- La Oliva'

        >>> lista_bullet_points([])
        ''

    """

    if not lista:
        return ""

    if not isinstance(lista, list):
        raise 'La lista no es de tipo list'
    # Bullet points de la lista
    lista_formateada = "\n".join([f"- {p}" for p in lista])

    return lista_formateada

def str_to_bool(v):
    """
    Convierte un valor en su representación booleana equivalente (solo en español).

    La función interpreta cadenas comunes en español como representaciones de valores booleanos.  
    Acepta variantes en minúsculas y mayúsculas, así como acentos (por ejemplo, ``sí``).  
    Si el valor no puede interpretarse como booleano, se devuelve sin modificar.

    :param v:
        Valor a convertir. Puede ser una cadena, número u otro tipo.
    :type v: Any
    :param idioma:
        Código de idioma para la interpretación.  
        Solo se admite ``'esp'`` (español).  
        Se mantiene este parámetro por coherencia con otras funciones.
    :type idioma: str

    :returns:
        - ``True`` si el valor representa afirmación (``"si"``, ``"sí"``, ``"verdadero"``, ``"cierto"`` o ``"1"``).  
        - ``False`` si el valor representa negación (``"no"``, ``"falso"``, ``"0"`` o ``None``).  
        - El mismo valor original si no puede determinarse una equivalencia booleana.
    :rtype: bool | Any

    :raises ValueError:
        Si el código de idioma no es ``'esp'``.

    **Ejemplo:**

    .. code-block:: python

        >>> str_to_bool("Sí")
        True
        >>> str_to_bool("no")
        False
        >>> str_to_bool(None)
        False
        >>> str_to_bool(1)
        1  # valor no modificado al no ser una cadena
    """

    if v is None:
        return False

    if isinstance(v, str):
        v = v.strip().lower()
        if v in {"si", "sí", "verdadero", "cierto", "1"}:
            return True
        if v in {"no", "falso", "0"}:
            return False

    return v

def bool_to_str(v, idioma: str ):
    """
    Convierte un valor booleano en su representación textual según el idioma indicado.

    La función traduce los valores booleanos ``True`` y ``False`` a su forma textual
    en español, inglés, alemán o francés.  
    Si el valor es ``None``, devuelve una representación equivalente a "Desconocido"
    en el idioma correspondiente.  
    Si el valor no es booleano ni ``None``, se devuelve sin modificar.

    :param v:
        Valor a convertir. Puede ser booleano, ``None`` u otro tipo.
    :type v: Any
    :param idioma:
        Código de idioma para la conversión.  
        Debe ser uno de: ``'esp'`` (español), ``'ing'`` (inglés),
        ``'ale'`` (alemán) o ``'fra'`` (francés).
    :type idioma: str

    :returns:
        - Cadena representando el valor booleano en el idioma correspondiente.  
        - ``"Desconocido"`` (o equivalente) si el valor es ``None``.  
        - El mismo valor original si no se puede determinar una conversión.
    :rtype: str | Any

    :raises ValueError:
        Si el código de idioma proporcionado no es válido.

    **Ejemplo:**

    .. code-block:: python

        >>> bool_to_str(True, "esp")
        'sí'
        >>> bool_to_str(False, "esp")
        'no'
        >>> bool_to_str(True, "ing")
        'yes'
        >>> bool_to_str(False, "ale")
        'nein'
        >>> bool_to_str(None, "fra")
        'Inconnu'
    """
    idioma = validador_idioma(idioma)

    traducciones = {
        "esp": {"true": "sí", "false": "no", "none": "Desconocido"},
        "ing": {"true": "yes", "false": "no", "none": "Unknown"},
        "ale": {"true": "ja", "false": "nein", "none": "Unbekannt"},
        "fra": {"true": "oui", "false": "non", "none": "Inconnu"},
    }

    if isinstance(v, bool):
        return traducciones[idioma]["true"] if v else traducciones[idioma]["false"]
    elif v is None:
        return traducciones[idioma]["none"]
    return v

def limpiar_json_profundo(obj):
    """
    Limpia recursivamente un objeto para hacerlo completamente serializable en JSON.

    Esta función transforma cualquier valor no serializable de forma recursiva dentro 
    de estructuras anidadas (diccionarios o listas).  
    Convierte tipos numéricos de ``NumPy``, identificadores ``UUID`` o valores ``NaN`` 
    en tipos compatibles con JSON, garantizando que el resultado pueda ser pasado sin error 
    a ``json.dump()`` o ``json.dumps()``.

    :param obj:
        Objeto que se desea limpiar. Puede ser un diccionario, lista, o cualquier estructura 
        anidada que contenga valores no serializables (por ejemplo, ``np.int64``, ``NaN``, ``UUID``, etc.).
    :type obj: Any

    :returns:
        Objeto equivalente al original pero con todos sus valores convertidos a tipos 
        compatibles con JSON (``int``, ``float``, ``str``, ``None`` o ``bool``).
    :rtype: Any

    :example:

        >>> import numpy as np, uuid, math
        >>> data = {
        ...     "id": uuid.uuid4(),
        ...     "valores": [np.int64(42), np.nan, np.float32(3.14)],
        ...     "bytes": b"hola mundo"
        ... }
        >>> limpiar_json_profundo(data)
        {
            'id': '550e8400-e29b-41d4-a716-446655440000',
            'valores': [42, None, 3.14],
            'bytes': 'hola mundo'
        }

    :note:
        - Los valores ``NaN`` se reemplazan por ``None``.  
        - Los objetos ``UUID`` se convierten a cadenas.  
        - Los tipos ``np.int*`` y ``np.float*`` se convierten a ``int`` o ``float`` nativos.  
        - Las secuencias de bytes se decodifican como ``UTF-8`` ignorando errores.

    """

    if isinstance(obj, dict):
        return {k: limpiar_json_profundo(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [limpiar_json_profundo(v) for v in obj]
    elif isinstance(obj, (np.integer, np.int64, np.int32)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj) if not math.isnan(obj) else None
    elif isinstance(obj, (uuid.UUID,)):
        return str(obj)
    elif isinstance(obj, (bytes, bytearray)):
        return obj.decode("utf-8", errors="ignore")
    else:
        return obj

def limpiar_signos(texto: str) -> str:
    """
    Elimina exclusivamente los signos de puntuación (puntos, comas, signos de exclamación, interrogación, comillas, etc.)
    de un texto, manteniendo todas las letras (incluidas acentuadas o de otros idiomas), números y espacios.

    Esta versión es segura para textos multilingües, ya que usa categorías Unicode para detectar
    la puntuación, sin afectar caracteres propios de otros alfabetos.

    :param texto:
        Cadena de texto a limpiar.
    :type texto: str

    :returns:
        Texto sin signos de puntuación, con los espacios normalizados (sin duplicados).
    :rtype: str

    :example:

        >>> limpiar_signos("¡Hola, mundo! Ça va? Grüße — привет!")
        'Hola mundo Ça va Grüße привет'

    :note:
        - Usa el módulo ``regex`` (no ``re``) para reconocer puntuación según las categorías Unicode.
        - No elimina acentos, diéresis, ni caracteres de alfabetos no latinos.
        - Los espacios múltiples se reemplazan por uno solo.

    """
    # Elimina cualquier carácter clasificado como puntuación Unicode
    texto_limpio = regex.sub(r"\p{P}+", "", texto)
    # Normaliza espacios duplicados
    texto_limpio = regex.sub(r"\s+", " ", texto_limpio)
    return texto_limpio.strip()

def validador_idioma(idioma:str):

    """
    Valida que el código de idioma proporcionado sea uno de los aceptados.

    Esta función comprueba si el valor de `idioma` pertenece al conjunto de idiomas válidos:
    español (``esp``), inglés (``ing``), alemán (``ale``) o francés (``fra``). 
    Si el idioma no es válido, se lanza una excepción ``ValueError``.

    :param idioma: Código de idioma a validar (por ejemplo, ``'esp'``, ``'ing'``).
    :type idioma: str
    :return: El código de idioma validado en minúsculas.
    :rtype: str
    :raises ValueError: Si el código de idioma no está entre los permitidos.
    
    **Ejemplo:**

    .. code-block:: python

        >>> validador_idioma("ESP")
        'esp'

        >>> validador_idioma("por")
        Traceback (most recent call last):
            ...
        ValueError: Idioma incorrecto: usa esp, ing, ale o fra
    """

    idiomas_validos = {"esp", "ing", "ale", "fra"}
    idioma = idioma.lower()
    if idioma in idiomas_validos:
        return idioma
    else:
        raise ValueError(f"Idioma incorrecto, idiomas validos: {idiomas_validos}")
    
def formateo_objeto_cacheado_esp(objeto_cacheado: dict, categoria: str, idioma: str) -> dict:
    """
    Formatea un objeto cacheado en idioma **español (ESP)** según su categoría,
    generando un diccionario listo para enviar al frontend.

    Esta función organiza, limpia y da formato al contenido proveniente del contexto
    cacheado (por ejemplo, desde Redis o Qdrant), adaptando los campos relevantes según
    la categoría de la entidad (pueblo, playa, evento, etc.).

    Además, construye una lista ``campos_interes`` con los nombres de los campos que
    contienen información útil para la interacción con el usuario o la generación
    de opciones en el frontend.

    :param objeto_cacheado: Objeto original recuperado desde Redis o Qdrant.
    :type objeto_cacheado: dict
    :param categoria: Categoría de la entidad (``'pueblo'``, ``'playa'``, ``'evento'``, ``'arq'``, ``'natural'`` o ``'municipio'``).
    :type categoria: str
    :param idioma: Idioma en que se desea formatear los textos booleanos (por compatibilidad con `bool_to_str`).
    :type idioma: str

    :returns: Diccionario con la información formateada y la lista ``campos_interes``.
    :rtype: dict
    """

    objeto_formateado = {}
    # --- Comunes a todas las categorías ---
    objeto_formateado["titulo"] = objeto_cacheado.get("titulo")
    objeto_formateado["informacion general"] = objeto_cacheado.get("resumen_informativo")
    objeto_formateado["historia"] = objeto_cacheado.get("historia")
    objeto_formateado["ubicacion"] = objeto_cacheado.get("enlace_maps")
    objeto_formateado["categoria"] = categoria

    # --- Por categoría ---
    if categoria == "pueblo":
        objeto_formateado["oferta gastronomica"] = objeto_cacheado.get("oferta_gastronomica")
        objeto_formateado["recomendaciones"] = (
            f'### ✨ Principales recomendaciones de {objeto_formateado["titulo"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("recomendaciones").split(";"))}\n\n'
        )
        objeto_formateado["playas"] = (
            f'### 🏝️ Playas destacadas de {objeto_formateado["titulo"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("playas_lst"))}\n\n'
        )
        objeto_formateado["eventos"] = (
            f'### 🎉 Eventos destacados de {objeto_formateado["titulo"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("eventos_lst"))}\n\n'
        )
        objeto_formateado["arquitectura"] = (
            f'### 🏛️ Arquitectura destacada de {objeto_formateado["titulo"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("arquitectura_lst"))}\n\n'
        )
        objeto_formateado["parajes naturales"] = (
            f'### 🌄 Parajes naturales destacados de {objeto_formateado["titulo"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("parajes_lst"))}\n\n'
        )
        objeto_formateado["informacion turistica"] = objeto_cacheado.get("informacion_turistica")

    elif categoria == "playa":
        objeto_formateado["duchas"] = f'{objeto_formateado["titulo"]} {objeto_cacheado.get("duchas")} tiene duchas.'
        objeto_formateado["restauracion en la playa"] = (
            f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("restauracion_en_la_playa"), idioma)} tiene restauracion en la playa.'
        )
        objeto_formateado["accesible minusvalidos"] = (
            f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("accesible_minusvalidos"), idioma)} tiene acceso para minusválidos.'
        )
        objeto_formateado["playa piedra"] = f'{objeto_formateado["titulo"]} {objeto_cacheado.get("accesible_minusvalidos")} es una playa de piedra.'
        objeto_formateado["peligrosidad playa"] = objeto_cacheado.get("peligrosidad_playa")
        objeto_formateado["parking"] = (
            f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} tiene parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "evento":
        objeto_formateado["precio entrada"] = f'El precio de entrada es {objeto_cacheado.get("precio_entrada")}'
        objeto_formateado["mes"] = f'El evento tiene lugar en {objeto_cacheado.get("mes")}'
        objeto_formateado["web"] = f'Puede acceder a la web en el siguiente enlace: {objeto_cacheado.get("web")}'
        objeto_formateado["parking"] = (
            f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} tiene parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "arq":
        objeto_formateado["precio entrada"] = f'El precio de entrada es {objeto_cacheado.get("precio_entrada")}'
        objeto_formateado["horario"] = objeto_cacheado.get("horario")
        objeto_formateado["parking"] = (
            f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} tiene parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "natural":
        objeto_formateado["origen geologico"] = objeto_cacheado.get("origen_geologico")
        objeto_formateado["restauracion dentro del paraje"] = (
            f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("restauracion_dentro_del_paraje"), idioma)} tiene restauracion dentro del paraje natural.'
        )
        objeto_formateado["oficina de informacion"] = (
            f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("oficina_de_informacion"), idioma)} tiene oficina de información.'
        )
        objeto_formateado["parking"] = (
            f'{objeto_formateado["titulo"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} tiene parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "municipio":
        objeto_formateado["oferta gastronomica"] = objeto_cacheado.get("oferta_gastronomica")
        objeto_formateado["recomendaciones"] = objeto_cacheado.get("recomendaciones")

    # --- Generar campos_interes ---
    campos_interes = [k for k, v in objeto_formateado.items() if v not in (None, "", [], {})]
    campos_interes = [campo for campo in campos_interes if campo not in ['titulo', 'categoria']]
    objeto_formateado["campos_interes"] = campos_interes

    return objeto_formateado

def formateo_objeto_cacheado_ing(objeto_cacheado: dict, categoria: str, idioma: str) -> dict:
    """
    Formatea un objeto cacheado en idioma **inglés (ING)** según su categoría,
    generando un diccionario listo para enviar al frontend.

    Esta función organiza, limpia y da formato al contenido proveniente del contexto
    cacheado (por ejemplo, desde Redis o Qdrant), adaptando los campos relevantes según
    la categoría de la entidad (village, beach, event, etc.).

    Además, construye una lista ``campos_interes`` con los nombres de los campos que
    contienen información útil para la interacción con el usuario o la generación
    de opciones en el frontend.

    :param objeto_cacheado: Objeto original recuperado desde Redis o Qdrant.
    :type objeto_cacheado: dict
    :param categoria: Categoría de la entidad (``'pueblo'``, ``'playa'``, ``'evento'``, ``'arq'``, ``'natural'`` o ``'municipio'``).
    :type categoria: str
    :param idioma: Idioma en que se desea formatear los textos booleanos (por compatibilidad con `bool_to_str`).
    :type idioma: str

    :returns: Diccionario con la información formateada y la lista ``campos_interes``.
    :rtype: dict
    """

    objeto_formateado = {}
    # --- Comunes a todas las categorías ---
    objeto_formateado["title"] = objeto_cacheado.get("titulo")
    objeto_formateado["general information"] = objeto_cacheado.get("resumen_informativo")
    objeto_formateado["history"] = objeto_cacheado.get("historia")
    objeto_formateado["location"] = objeto_cacheado.get("enlace_maps")
    objeto_formateado["categoria"] = categoria

    # --- Por categoría ---
    if categoria == "pueblo":
        objeto_formateado["gastronomic offer"] = objeto_cacheado.get("oferta_gastronomica")
        objeto_formateado["recommendations"] = (
            f'### ✨ Main recommendations for {objeto_formateado["title"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("recomendaciones").split(";"))}\n\n'
        )
        objeto_formateado["beaches"] = (
            f'### 🏝️ Featured beaches in {objeto_formateado["title"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("playas_lst"))}\n\n'
        )
        objeto_formateado["events"] = (
            f'### 🎉 Featured events in {objeto_formateado["title"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("eventos_lst"))}\n\n'
        )
        objeto_formateado["architecture"] = (
            f'### 🏛️ Featured architecture in {objeto_formateado["title"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("arquitectura_lst"))}\n\n'
        )
        objeto_formateado["natural areas"] = (
            f'### 🌄 Featured natural areas in {objeto_formateado["title"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("parajes_lst"))}\n\n'
        )
        objeto_formateado["tourist information"] = objeto_cacheado.get("informacion_turistica")

    elif categoria == "playa":
        objeto_formateado["showers"] = f'{objeto_formateado["title"]} {objeto_cacheado.get("duchas")} has showers.'
        objeto_formateado["beach restaurants"] = (
            f'{objeto_formateado["title"]} {bool_to_str(objeto_cacheado.get("restauracion_en_la_playa"), idioma)} has restaurants on the beach.'
        )
        objeto_formateado["wheelchair access"] = (
            f'{objeto_formateado["title"]} {bool_to_str(objeto_cacheado.get("accesible_minusvalidos"), idioma)} has wheelchair access.'
        )
        objeto_formateado["rocky beach"] = f'{objeto_formateado["title"]} {objeto_cacheado.get("accesible_minusvalidos")} is a rocky beach.'
        objeto_formateado["beach danger level"] = objeto_cacheado.get("peligrosidad_playa")
        objeto_formateado["parking"] = (
            f'{objeto_formateado["title"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} has parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "evento":
        objeto_formateado["entry fee"] = f'The entry fee is {objeto_cacheado.get("precio_entrada")}'
        objeto_formateado["month"] = f'The event takes place in {objeto_cacheado.get("mes")}'
        objeto_formateado["website"] = f'You can visit the website here: {objeto_cacheado.get("web")}'
        objeto_formateado["parking"] = (
            f'{objeto_formateado["title"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} has parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "arq":
        objeto_formateado["entry fee"] = f'The entry fee is {objeto_cacheado.get("precio_entrada")}'
        objeto_formateado["opening hours"] = objeto_cacheado.get("horario")
        objeto_formateado["parking"] = (
            f'{objeto_formateado["title"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} has parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "natural":
        objeto_formateado["geological origin"] = objeto_cacheado.get("origen_geologico")
        objeto_formateado["restaurant inside the park"] = (
            f'{objeto_formateado["title"]} {bool_to_str(objeto_cacheado.get("restauracion_dentro_del_paraje"), idioma)} has a restaurant inside the natural area.'
        )
        objeto_formateado["information office"] = (
            f'{objeto_formateado["title"]} {bool_to_str(objeto_cacheado.get("oficina_de_informacion"), idioma)} has an information office.'
        )
        objeto_formateado["parking"] = (
            f'{objeto_formateado["title"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} has parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "municipio":
        objeto_formateado["gastronomic offer"] = objeto_cacheado.get("oferta_gastronomica")
        objeto_formateado["recommendations"] = objeto_cacheado.get("recomendaciones")

    # --- Generate campos_interes ---
    campos_interes = [k for k, v in objeto_formateado.items() if v not in (None, "", [], {})]
    campos_interes = [campo for campo in campos_interes if campo not in ['title', 'categoria']]
    objeto_formateado["campos_interes"] = campos_interes  # Se mantiene en español para el frontend

    return objeto_formateado

def formateo_objeto_cacheado_fra(objeto_cacheado: dict, categoria: str, idioma: str) -> dict:
    """
    Formatea un objeto cacheado en idioma **francés (FRA)** según su categoría,
    generando un diccionario listo para enviar al frontend.

    Esta función organiza, limpia y da formato al contenido proveniente del contexto
    cacheado (por ejemplo, desde Redis o Qdrant), adaptando los campos relevantes según
    la categoría de la entidad (village, plage, événement, etc.).

    Además, construye una lista ``campos_interes`` con los nombres de los campos que
    contienen información útil para la interacción con el usuario o la generación
    de opciones en el frontend.

    :param objeto_cacheado: Objeto original recuperado desde Redis o Qdrant.
    :type objeto_cacheado: dict
    :param categoria: Categoría de la entidad (``'pueblo'``, ``'playa'``, ``'evento'``, ``'arq'``, ``'natural'`` o ``'municipio'``).
    :type categoria: str
    :param idioma: Idioma en que se desea formatear los textos booleanos (por compatibilidad con `bool_to_str`).
    :type idioma: str

    :returns: Diccionario con la información formateada y la lista ``campos_interes``.
    :rtype: dict
    """

    objeto_formateado = {}
    # --- Comunes a todas las categorías ---
    objeto_formateado["titre"] = objeto_cacheado.get("titulo")
    objeto_formateado["informations générales"] = objeto_cacheado.get("resumen_informativo")
    objeto_formateado["histoire"] = objeto_cacheado.get("historia")
    objeto_formateado["emplacement"] = objeto_cacheado.get("enlace_maps")
    objeto_formateado["categoria"] = categoria

    # --- Por categoría ---
    if categoria == "pueblo":
        objeto_formateado["offre gastronomique"] = objeto_cacheado.get("oferta_gastronomica")
        objeto_formateado["recommandations"] = (
            f'### ✨ Principales recommandations pour {objeto_formateado["titre"]} :\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("recomendaciones").split(";"))}\n\n'
        )
        objeto_formateado["plages"] = (
            f'### 🏝️ Plages emblématiques de {objeto_formateado["titre"]} :\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("playas_lst"))}\n\n'
        )
        objeto_formateado["événements"] = (
            f'### 🎉 Événements notables à {objeto_formateado["titre"]} :\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("eventos_lst"))}\n\n'
        )
        objeto_formateado["architecture"] = (
            f'### 🏛️ Architecture remarquable à {objeto_formateado["titre"]} :\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("arquitectura_lst"))}\n\n'
        )
        objeto_formateado["zones naturelles"] = (
            f'### 🌄 Espaces naturels remarquables autour de {objeto_formateado["titre"]} :\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("parajes_lst"))}\n\n'
        )
        objeto_formateado["informations touristiques"] = objeto_cacheado.get("informacion_turistica")

    elif categoria == "playa":
        objeto_formateado["douches"] = f'{objeto_formateado["titre"]} {objeto_cacheado.get("duchas")} dispose de douches.'
        objeto_formateado["restaurants sur la plage"] = (
            f'{objeto_formateado["titre"]} {bool_to_str(objeto_cacheado.get("restauracion_en_la_playa"), idioma)} dispose de restaurants sur la plage.'
        )
        objeto_formateado["accès handicapés"] = (
            f'{objeto_formateado["titre"]} {bool_to_str(objeto_cacheado.get("accesible_minusvalidos"), idioma)} est accessible aux personnes à mobilité réduite.'
        )
        objeto_formateado["plage rocheuse"] = f'{objeto_formateado["titre"]} {objeto_cacheado.get("accesible_minusvalidos")} est une plage rocheuse.'
        objeto_formateado["niveau de danger de la plage"] = objeto_cacheado.get("peligrosidad_playa")
        objeto_formateado["parking"] = (
            f'{objeto_formateado["titre"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} dispose d’un parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "evento":
        objeto_formateado["prix d’entrée"] = f'Le prix d’entrée est {objeto_cacheado.get("precio_entrada")}'
        objeto_formateado["mois"] = f'L’événement a lieu en {objeto_cacheado.get("mes")}'
        objeto_formateado["site web"] = f'Vous pouvez consulter le site web ici : {objeto_cacheado.get("web")}'
        objeto_formateado["parking"] = (
            f'{objeto_formateado["titre"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} dispose d’un parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "arq":
        objeto_formateado["prix d’entrée"] = f'Le prix d’entrée est {objeto_cacheado.get("precio_entrada")}'
        objeto_formateado["horaires d’ouverture"] = objeto_cacheado.get("horario")
        objeto_formateado["parking"] = (
            f'{objeto_formateado["titre"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} dispose d’un parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "natural":
        objeto_formateado["origine géologique"] = objeto_cacheado.get("origen_geologico")
        objeto_formateado["restaurant dans le parc"] = (
            f'{objeto_formateado["titre"]} {bool_to_str(objeto_cacheado.get("restauracion_dentro_del_paraje"), idioma)} dispose d’un restaurant dans la zone naturelle.'
        )
        objeto_formateado["bureau d’information"] = (
            f'{objeto_formateado["titre"]} {bool_to_str(objeto_cacheado.get("oficina_de_informacion"), idioma)} dispose d’un bureau d’information.'
        )
        objeto_formateado["parking"] = (
            f'{objeto_formateado["titre"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} dispose d’un parking. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "municipio":
        objeto_formateado["offre gastronomique"] = objeto_cacheado.get("oferta_gastronomica")
        objeto_formateado["recommandations"] = objeto_cacheado.get("recomendaciones")

    # --- Générer les "champs d’intérêt" ---
    campos_interes = [k for k, v in objeto_formateado.items() if v not in (None, "", [], {})]
    campos_interes = [campo for campo in campos_interes if campo not in ['titre', 'categoria']]
    objeto_formateado["campos_interes"] = campos_interes  # Conservée en espagnol pour le frontend

    return objeto_formateado

def formateo_objeto_cacheado_ale(objeto_cacheado: dict, categoria: str, idioma: str) -> dict:
    """
    Formatea un objeto cacheado en idioma **alemán (ALE)** según su categoría,
    generando un diccionario listo para enviar al frontend.

    Esta función organiza, limpia y da formato al contenido proveniente del contexto
    cacheado (por ejemplo, desde Redis o Qdrant), adaptando los campos relevantes según
    la categoría de la entidad (Dorf, Strand, Veranstaltung, etc.).

    Además, construye una lista ``campos_interes`` con los nombres de los campos que
    contienen información útil para la interacción con el usuario o la generación
    de opciones en el frontend.

    :param objeto_cacheado: Objeto original recuperado desde Redis o Qdrant.
    :type objeto_cacheado: dict
    :param categoria: Categoría de la entidad (``'pueblo'``, ``'playa'``, ``'evento'``, ``'arq'``, ``'natural'`` o ``'municipio'``).
    :type categoria: str
    :param idioma: Idioma en que se desea formatear los textos booleanos (por compatibilidad con `bool_to_str`).
    :type idioma: str

    :returns: Diccionario con la información formateada y la lista ``campos_interes``.
    :rtype: dict
    """

    objeto_formateado = {}
    # --- Comunes a todas las categorías ---
    objeto_formateado["titel"] = objeto_cacheado.get("titulo")
    objeto_formateado["allgemeine informationen"] = objeto_cacheado.get("resumen_informativo")
    objeto_formateado["geschichte"] = objeto_cacheado.get("historia")
    objeto_formateado["standort"] = objeto_cacheado.get("enlace_maps")
    objeto_formateado["categoria"] = categoria

    # --- Por categoría ---
    if categoria == "pueblo":
        objeto_formateado["gastronomisches angebot"] = objeto_cacheado.get("oferta_gastronomica")
        objeto_formateado["empfehlungen"] = (
            f'### ✨ Wichtige Empfehlungen für {objeto_formateado["titel"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("recomendaciones").split(";"))}\n\n'
        )
        objeto_formateado["strände"] = (
            f'### 🏝️ Beliebte Strände in {objeto_formateado["titel"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("playas_lst"))}\n\n'
        )
        objeto_formateado["veranstaltungen"] = (
            f'### 🎉 Wichtige Veranstaltungen in {objeto_formateado["titel"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("eventos_lst"))}\n\n'
        )
        objeto_formateado["architektur"] = (
            f'### 🏛️ Bemerkenswerte Architektur in {objeto_formateado["titel"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("arquitectura_lst"))}\n\n'
        )
        objeto_formateado["natürliche gebiete"] = (
            f'### 🌄 Bedeutende Naturgebiete in der Nähe von {objeto_formateado["titel"]}:\n\n'
            f'{lista_bullet_points(objeto_cacheado.get("parajes_lst"))}\n\n'
        )
        objeto_formateado["touristische informationen"] = objeto_cacheado.get("informacion_turistica")

    elif categoria == "playa":
        objeto_formateado["duschen"] = f'{objeto_formateado["titel"]} {objeto_cacheado.get("duchas")} verfügt über Duschen.'
        objeto_formateado["restaurants am strand"] = (
            f'{objeto_formateado["titel"]} {bool_to_str(objeto_cacheado.get("restauracion_en_la_playa"), idioma)} verfügt über Restaurants am Strand.'
        )
        objeto_formateado["barrierefreier zugang"] = (
            f'{objeto_formateado["titel"]} {bool_to_str(objeto_cacheado.get("accesible_minusvalidos"), idioma)} ist barrierefrei zugänglich.'
        )
        objeto_formateado["steinstrand"] = f'{objeto_formateado["titel"]} {objeto_cacheado.get("accesible_minusvalidos")} ist ein Steinstrand.'
        objeto_formateado["gefahrenstufe des strandes"] = objeto_cacheado.get("peligrosidad_playa")
        objeto_formateado["parkplatz"] = (
            f'{objeto_formateado["titel"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} verfügt über einen Parkplatz. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "evento":
        objeto_formateado["eintrittspreis"] = f'Der Eintrittspreis beträgt {objeto_cacheado.get("precio_entrada")}'
        objeto_formateado["monat"] = f'Das Ereignis findet im Monat {objeto_cacheado.get("mes")} statt.'
        objeto_formateado["webseite"] = f'Sie können die Website hier besuchen: {objeto_cacheado.get("web")}'
        objeto_formateado["parkplatz"] = (
            f'{objeto_formateado["titel"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} verfügt über einen Parkplatz. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "arq":
        objeto_formateado["eintrittspreis"] = f'Der Eintrittspreis beträgt {objeto_cacheado.get("precio_entrada")}'
        objeto_formateado["öffnungszeiten"] = objeto_cacheado.get("horario")
        objeto_formateado["parkplatz"] = (
            f'{objeto_formateado["titel"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} verfügt über einen Parkplatz. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "natural":
        objeto_formateado["geologischer ursprung"] = objeto_cacheado.get("origen_geologico")
        objeto_formateado["restaurant im park"] = (
            f'{objeto_formateado["titel"]} {bool_to_str(objeto_cacheado.get("restauracion_dentro_del_paraje"), idioma)} verfügt über ein Restaurant im Naturgebiet.'
        )
        objeto_formateado["informationsbüro"] = (
            f'{objeto_formateado["titel"]} {bool_to_str(objeto_cacheado.get("oficina_de_informacion"), idioma)} verfügt über ein Informationsbüro.'
        )
        objeto_formateado["parkplatz"] = (
            f'{objeto_formateado["titel"]} {bool_to_str(objeto_cacheado.get("parking"), idioma)} verfügt über einen Parkplatz. {objeto_cacheado.get("descripcion_parking")}'
        )

    elif categoria == "municipio":
        objeto_formateado["gastronomisches angebot"] = objeto_cacheado.get("oferta_gastronomica")
        objeto_formateado["empfehlungen"] = objeto_cacheado.get("recomendaciones")

    # --- Generar campos_interes ---
    campos_interes = [k for k, v in objeto_formateado.items() if v not in (None, "", [], {})]
    campos_interes = [campo for campo in campos_interes if campo not in ['titel', 'categoria']]
    objeto_formateado["campos_interes"] = campos_interes  # Se mantiene en español para coherencia con el frontend

    return objeto_formateado

