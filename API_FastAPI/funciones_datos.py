import pandas as pd
import json
import os
import uuid
import numpy as np
import math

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

    # Extraccion de datos por paginas del excel ALOJAMIENTOS
    alojamientos = pd.read_excel(path_excel, sheet_name='alojamientos_web')

    # Diccionario con las fichas de alojamientos en formato markdown
    alojamientos_markdown = alojamientos_dict_markdown(alojamientos)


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
            if element["properties"]["denominacion"] in alojamientos_markdown:
                element['properties']['informacion_turistica'] = f'La oferta turistica en {element["properties"]["denominacion"]} es la siguiente:\n\n\n{alojamientos_markdown[element["properties"]["denominacion"]]}'
            else:
                element['properties']['informacion_turistica'] = f'No hay alojamientos disponibles en {element["properties"]["denominacion"]}.'
            
            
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
    
    return geojson_data

def alojamientos_dict_markdown(alojamientos_data: pd.DataFrame) -> dict:
    """
    Funcion que crea un diccionario con la informacion de alojamientos en formato markdown para cada pueblo

    Args:
        alojamientos_data (pd.DataFrame): Dataframe con los datos de los alojamientos

    Returns:
        dict: Diccionario con la informacion de alojamientos en formato markdown para cada pueblo
    """

    # Seleccion de variables de alojamientos
    alojamiento_dict = dict()

    pueblos_set = set(alojamientos_data['Pueblo'].tolist())
    
    for pueblo in pueblos_set:
        
        alojamientos = alojamientos_data[alojamientos_data['Pueblo'] == pueblo].groupby(['clasificacion','tipologia','modalidad'])['plazas'].agg(['sum', 'max', 'min']).rename(columns={'sum': 'Habitaciones totales', 'max': 'Máximo de habitaciones', 'min': 'Mínimo de habitaciones'})
        alojamientos_final = alojamientos[alojamientos['Habitaciones totales'] > 0].reset_index()
        
        alojamiento_dict[pueblo] = alojamientos_final.to_markdown()

    return alojamiento_dict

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

async def ficha_municipio_la_oliva(datos_generales_la_oliva:dict ,idioma:str = 'esp'):


    resumen_informativo = (
    "La Oliva es un municipio situado en el norte de Fuerteventura, provincia de Las Palmas, Canarias, "
    "y es el segundo más extenso de la isla, con 356 km² y unos 28,000 habitantes. "
    "Incluye poblaciones como Corralejo, El Cotillo y la Isla de Lobos, contando con parajes naturales destacados "
    "como el Parque Natural de las Dunas de Corralejo y la Montaña de Tindaya. "
    "Su economía tradicional se basó en la agricultura y ganadería, aunque hoy predominan el turismo y la restauración. "
    "Fue capital insular entre 1834 y 1860 y conserva patrimonio como la Casa de los Coroneles. "
    "Dentro del municipio se han identificado y clasificado como 'siete maravillas', distintas categorías que destacan "
    "por su relevancia cultural, histórica y natural:\n\n"
    f"Arquitectura: La Oliva conserva {len(datos_generales_la_oliva['arq'])} elementos arquitectónicos.\n\n"
    f"Eventos: El municipio celebra {len(datos_generales_la_oliva['evento'])} eventos.\n\n"
    f"Paisajes Naturales: El patrimonio medioambiental de La Oliva incluye {len(datos_generales_la_oliva['natural'])} enclaves.\n\n"
    f"Playas: La costa del municipio cuenta con {len(datos_generales_la_oliva['playa'])} playas.\n\n"
    f"Pueblos: En el término municipal se localizan {len(datos_generales_la_oliva['pueblo'])} pueblos.\n\n"
    f"Alojamientos: La oferta turística incluye {len(datos_generales_la_oliva['alo'])} alojamientos."
    )

    
    
    historia = """
    La Oliva surgió tras la conquista de Fuerteventura en 1405, siendo inicialmente un asentamiento agrícola vinculado a los acebuches (olivos silvestres).
    En el siglo XVIII alcanzó importancia militar y política con la llegada de los Coroneles, que fijaron su residencia en la Casa de los Coroneles.
    Fue capital insular de 1834 a 1860, perdiendo luego protagonismo frente a Puerto de Cabras por la caída del sistema señorial y la emigración.
    """

    oferta_gastronomica = """La oferta gastronómica de La Oliva destaca por platos tradicionales como la carne de cabra, el pescado local (vieja, cherne, corvina) y mariscos frescos.
    Se acompaña de papas arrugadas con mojo y queso majorero, símbolo de la isla."""

    recomendaciones = """
    Para una visita a La Oliva, se recomienda empezar por el casco histórico, visitando la Casa de los Coroneles y la Iglesia de Nuestra Señora de la Candelaria,
    claves para conocer la historia local. No hay que perderse el Museo del Grano en la Casa de la Cilla y el Centro de Arte Canario.
    Excursiones al Parque Natural de las Dunas de Corralejo y la Montaña Tindaya ofrecen contacto con la naturaleza. 
    En El Cotillo, sus playas y el mercado artesanal del atardecer son imperdibles. Además, la gastronomía local se vive en sus restaurantes con platos típicos y eventos gastronómicos anuales."""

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