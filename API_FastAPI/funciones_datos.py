import pandas as pd
import json
import os
import uuid
import numpy as np
import math
import re

from qdrant_client import  models

from fastembed import TextEmbedding


def excel_to_geojson(path_excel: str, path_geojson: str):
    """
    Funcion que extrae los datos de un excel y los inserta en un geojson
    """
    # Extraccion de datos del Geojson en donde encontramos las fichas.
    if os.path.exists(path_geojson):
        with open(path_geojson, 'r', encoding='utf-8') as f:
            geojson_data =  json.load(f)

    # Extraccion de datos por paginas del excel 
    pueblos = pd.read_excel(path_excel, sheet_name='Pueblos')
    playas = pd.read_excel(path_excel, sheet_name='Playas')
    eventos = pd.read_excel(path_excel, sheet_name='Eventos')
    arquitectura = pd.read_excel(path_excel, sheet_name='Arquitectura')
    parajes = pd.read_excel(path_excel, sheet_name='Paraje Natural')

    
    for element in geojson_data['features']:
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
    geojson_data['features'] = [
        f for f in geojson_data['features']
        if f['properties'].get('categoria') != 'alo'
    ]
    
    return geojson_data

def prepare_bulk_qdrant_elastic(geojson: dict, db: str, dense_embedding_model:TextEmbedding=None, idioma: str = 'esp', index_name: str = 'la_oliva'):

    if idioma in ("esp", "ing"):
        index_name = f"{index_name}_{idioma}"
    else:
        raise ValueError("Idioma incorrecto en insercion_datos_ElasticS: usa 'esp' o 'ing'")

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

def logging_consultas(file_path: str, consulta, similitud_coseno: float, RAG_behaviour: str, user_id:str=None):

    # Crear carpeta si no existe
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    log_entry = {
    "timestamp": pd.Timestamp.now(),
    "user_query": consulta,
    "qdrant_score": similitud_coseno,
    "response_type": RAG_behaviour,
    "user_id": str(user_id)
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

async def ficha_municipio_la_oliva(idioma:str = 'esp'):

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
                "categoria": "Municipio",
                "titulo": "Municipio de La Oliva",
                "resumen_informativo" : resumen_informativo,
                "historia" : historia,
                "oferta_gastronomica" : oferta_gastronomica,
                "recomendaciones" : recomendaciones,
                "enlace_maps": "https://www.google.com/maps/place/La+Oliva,+Las+Palmas/@28.6098745,-13.9510586,11z",
                "globalid" : str(uuid.uuid4())
                }

    
    return ficha_LA_OLIVA

def lista_bullet_points(lista:list):

    if not lista:
        return ""

    if not isinstance(lista, list):
        raise 'La lista no es de tipo list'
    # Bullet points de la lista
    lista_formateada = "\n".join([f"- {p}" for p in lista])

    return lista_formateada

def str_to_bool(v):

    if v is None:
        return False
    
    if isinstance(v, str):
        v = v.strip().lower()
        if v in ["si", "sí", "true", "1"]:
            return True
        if v in ["no", "false", "0"]:
            return False
    return v

def bool_to_str(v):
    if isinstance(v, bool):
        return "sí" if v else "no"
    elif v is None:
        return "Desconocido"
    return v

def limpiar_json_profundo(obj):
    """Convierte cualquier valor no serializable (NaN, np.int64, UUID, etc.) en algo seguro."""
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
    Elimina signos de puntuación, interrogación, exclamación y caracteres especiales
    dejando solo letras, números y espacios.
    No elimina tildes ni la letra ñ.
    """
    # Sustituye cualquier carácter que NO sea letra, número, espacio o vocal acentuada
    texto_limpio = re.sub(r"[^\w\sáéíóúÁÉÍÓÚñÑ]", "", texto)
    # Elimina espacios duplicados
    texto_limpio = re.sub(r"\s+", " ", texto_limpio)
    return texto_limpio.strip()