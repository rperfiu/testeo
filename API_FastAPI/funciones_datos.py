import pandas as pd
import json
import os

def excel_to_geojson(path_excel: str, path_geojson: str):
    """
    Funcion que extrae los datos de un excel y los inserta en un geojson
    """
    # Extraccion de datos del Geojson en donde encontramos las fichas.
    with open(path_geojson, 'r', encoding='utf-8') as f:
        geojson_data = json.load(f)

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
            
        # Arquitectura
        elif element['properties']['denominacion'] in list(arquitectura['nombre']):
            # Insercion resumen_informativo
            element['properties']['resumen_informativo'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'resumen_informativo'].iloc[0]
            # Insercion coste_entrada
            element['properties']['precio_entrada'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'precio_entrada'].iloc[0]
            # Insercion horario_apertura
            element['properties']['horario_apertura'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'horario_apertura'].iloc[0]
            # Insercion horario_cierre
            element['properties']['horario_apertura'] = arquitectura.loc[arquitectura['nombre'] == element['properties']['denominacion'], 'horario_cierre'].iloc[0]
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

def logging_consultas(file_path: str, consulta, similitud_coseno: float, RAG_behaviour: str):

    # Crear carpeta si no existe
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    log_entry = {
    "timestamp": pd.Timestamp.now(),
    "user_query": consulta,
    "qdrant_score": similitud_coseno,
    "response_type": RAG_behaviour,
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