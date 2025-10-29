from API_FastAPI.funciones_redis import formateador_objeto_cacheado, recuperar_objeto_redis
from API_FastAPI.funciones_elasticsearch import busqueda_por_consulta_ElasticS, busqueda_por_keyword_ElasticS, consulta_titulo_elastic, deteccion_categoria_ElasticS, busqueda_por_categoria_elastic
from API_FastAPI.funciones_qdrant import consulta_qdrant_embedding
import json
import random
import unicodedata

from API_FastAPI.funciones_datos import validador_idioma



async def caso1_retrieval(titulo_elastic, top1, score, idioma):
    """
    Gestiona el **Caso 1** del flujo RAG:  
    cuando se encuentra un título exacto en Elasticsearch o un resultado 
    con alta similitud en Qdrant.

    Este caso corresponde al escenario de **recuperación directa (Retrieval)**, 
    donde no es necesario generar una respuesta con modelo de lenguaje porque 
    ya se dispone de un objeto de información relevante y estructurado.

    Dependiendo de la fuente del resultado:
      - Si ``titulo_elastic`` no es ``None``, se considera un *match exacto* en Elasticsearch.  
      - Si ``top1`` existe y el ``score`` de similitud ≥ 0.8, se considera una recuperación
        de alta confianza desde Qdrant.

    En ambos casos, se formatea el objeto mediante :func:`formateador_objeto_cacheado`
    y se devuelve una respuesta estructurada con metadatos del comportamiento RAG.

    :param titulo_elastic:
        Documento devuelto por Elasticsearch si se encuentra un título exacto.  
        Normalmente corresponde a un diccionario con los campos del documento.
    :type titulo_elastic: dict | None

    :param top1:
        Punto (documento) devuelto por Qdrant como resultado más similar.  
        Se espera que contenga un atributo ``payload`` con los datos del documento.
    :type top1: qdrant_client.models.ScoredPoint | None

    :param score:
        Puntuación de similitud asociada al resultado de Qdrant.  
        Se usa para determinar si la coincidencia supera el umbral (≥ 0.8).
    :type score: float

    :raises Exception:
        Si ocurre un error durante el formateo del objeto o la construcción del resultado.

    :returns:
        Un diccionario con la información formateada para el flujo RAG.  
        Contiene las siguientes claves:

        - **RAG_behaviour** (*str*) - comportamiento del sistema, siempre ``"Retrieval"`` en este caso.  
        - **json_payload** (*dict*) - objeto de datos estructurado formateado.  
        - **opciones** (*list*) - lista de campos relevantes para la interacción.  
        - **score** (*float*) - puntuación de similitud o 1.0 si el título es exacto.  

        Si no se cumple ninguna condición, no se devuelve ningún valor (``None``).
    :rtype: dict | None

    :example:

        >>> result = await caso1_retrieval(titulo_elastic=doc_elastic, top1=None, score=1.0)
        CASO 1: Titulo exacto encontrado en Elastic
        >>> result["RAG_behaviour"]
        'Retrieval'

        >>> result = await caso1_retrieval(titulo_elastic=None, top1=doc_qdrant, score=0.85)
        CASO 1: Contexto encontrado en Qdrant con alta similitud
        >>> result["score"]
        0.85
    """
    # ---- Caso 1: Alto umbral de similitud o titulo exacto en Elastic
    try:
        if titulo_elastic:
            print("CASO 1: Titulo exacto encontrado en Elastic")
            objeto_formateado = formateador_objeto_cacheado(titulo_elastic,idioma)
            return {
                "RAG_behaviour": "Retrieval",
                "json_payload": objeto_formateado,
                "opciones": objeto_formateado['campos_interes'],
                "score": 1.0
            }

        elif top1 and score >= 0.8:
            print("CASO 1: Contexto encontrado en Qdrant con alta similitud")
            objeto_formateado = formateador_objeto_cacheado(top1.payload,idioma)
            return {
                "RAG_behaviour": "Retrieval",
                "json_payload": objeto_formateado,
                "opciones": objeto_formateado['campos_interes'],
                "score": score
            }
    except Exception as e:
        raise Exception(f"Caso 1 Error: {e}")
    
async def caso2_cache(objeto_cacheado, score):

    """
    Gestiona el **Caso 2** del flujo RAG:  
    cuando se recupera un objeto previamente cacheado (desde Redis).

    Este caso corresponde a la recuperación de contexto **desde la caché**, 
    evitando una nueva consulta a Elasticsearch o Qdrant.  
    El objeto cacheado se normaliza (decodificando su contenido JSON si es necesario)
    y se devuelve formateado para ser usado directamente por el sistema RAG.

    :param objeto_cacheado:
        Objeto recuperado desde Redis u otro sistema de caché.  
        Debe contener la clave ``"json_payload"`` con los datos originales 
        en formato dict o cadena JSON.
    :type objeto_cacheado: dict | None

    :param score:
        Puntuación de similitud o confianza asociada al contexto cacheado.  
        Se mantiene para consistencia con los demás casos del flujo RAG.
    :type score: float

    :raises Exception:
        - Si ocurre un error al decodificar el campo ``json_payload``.  
        - Si se produce un fallo general durante la normalización o retorno de datos.

    :returns:
        Un diccionario con la información formateada del contexto cacheado.  
        Contiene las siguientes claves:

        - **RAG_behaviour** (*str*) - comportamiento del sistema, siempre ``"Contextual"`` en este caso.  
        - **json_payload** (*dict*) - contenido del objeto cacheado ya normalizado.  
        - **opciones** (*list*) - lista de campos relevantes del contexto (clave ``campos_interes``).  
        - **score** (*float*) - puntuación de similitud o confianza asociada.  

        Si no se proporciona un objeto cacheado válido, no devuelve ningún valor (``None``).
    :rtype: dict | None

    :example:

        >>> cached_obj = {
        ...     "json_payload": '{"titulo": "Playa del Moro", "campos_interes": ["historia", "oferta_gastronomica"]}'
        ... }
        >>> result = await caso2_cache(cached_obj, score=0.9)
        CASO 2: Objeto cacheado en Redis
        >>> result["RAG_behaviour"]
        'Contextual'
        >>> result["opciones"]
        ['historia', 'oferta_gastronomica']
    """

    try:
        if objeto_cacheado:
            # --- Normalizar json_payload ---
            raw_payload = objeto_cacheado.get("json_payload")
            if isinstance(raw_payload, str):
                try:
                    raw_payload = json.loads(raw_payload)
                except json.JSONDecodeError as e:
                    raise Exception(f"Error decodificando json_payload desde Redis: {e}")

            objeto_formateado = raw_payload
            print("CASO 2: Objeto cacheado en Redis")

            return {
                "RAG_behaviour": "Contextual",
                "json_payload": objeto_formateado,
                "opciones": objeto_formateado.get("campos_interes", []),
                "score": score
            }

    except Exception as e:
        raise Exception(f"Error al recuperar objeto cacheado: {e}")
    
async def caso3_validacion(titulos, objeto_cacheado, score):
    """
    Gestiona el **Caso 3** del flujo RAG:  
    cuando se requiere **validar o enumerar posibles opciones** (títulos) tras una búsqueda ambigua.

    Este caso ocurre cuando se obtienen múltiples resultados relevantes (``titulos``)
    pero no existe un contexto cacheado ni una coincidencia directa, por lo que 
    el sistema debe ofrecer al usuario una lista de opciones a validar antes de continuar.

    :param titulos:
        Lista de títulos obtenidos tras una búsqueda en Elasticsearch o Qdrant.  
        Representan las posibles opciones que el usuario podría querer seleccionar.
    :type titulos: list[str] | None

    :param objeto_cacheado:
        Objeto previamente almacenado en caché.  
        Si no es ``None``, este caso no se ejecuta (se prioriza el **Caso 2**).
    :type objeto_cacheado: dict | None

    :param score:
        Puntuación de similitud o confianza media de los resultados propuestos.  
        Se incluye para coherencia con el resto de los casos del flujo RAG.
    :type score: float

    :raises Exception:
        Si ocurre un error inesperado durante la validación o construcción de la respuesta.

    :returns:
        Un diccionario con los datos estructurados del caso de validación.  
        Contiene las siguientes claves:

        - **RAG_behaviour** (*str*) - comportamiento del sistema, siempre ``"Validacion"`` en este caso.  
        - **opciones** (*list[str]*) - lista de títulos sugeridos al usuario para elegir.  
        - **json_payload** (*dict*) - instrucción contextual para el modelo o interfaz 
          (por defecto: ``{'instruccion': 'Enumera los titulos facilitados'}``).  
        - **score** (*float*) - puntuación de relevancia promedio de los resultados.

        Si no se cumplen las condiciones del caso, no devuelve ningún valor (``None``).
    :rtype: dict | None

    :example:

        >>> titulos = [
        ...     "Playa del Moro",
        ...     "Playa del Castillo",
        ...     "Playa de Corralejo"
        ... ]
        >>> result = await caso3_validacion(titulos=titulos, objeto_cacheado=None, score=0.7)
        CASO 3: Validacion de titulos
        >>> result["RAG_behaviour"]
        'Validacion'
        >>> result["opciones"]
        ['Playa del Moro', 'Playa del Castillo', 'Playa de Corralejo']
    """
    # ---- Caso 3: Validacion de titulos
    try:
        if titulos and objeto_cacheado is None:
            print("CASO 3: Validacion de titulos")
            
            return {
                "RAG_behaviour": "Validacion",
                "opciones": titulos,
                "json_payload": {'instruccion': 'Enumera los titulos facilitados'},
                "score": score
            }
        
    except Exception as e:
        raise Exception(f"[Caso 3] Error: {e}")
    
async def caso4_categoria_sin_objeto(categoria_encontrada, Elastic_client, index_name_elastic, score):

    """
    Gestiona el **Caso 4** del flujo RAG:  
    cuando se detecta una **categoría general** en la consulta, pero **no existe un objeto 
    cacheado o resultado específico**.

    En este escenario, el sistema asume que el usuario realiza una **pregunta exploratoria**
    (por ejemplo: *“¿Qué playas hay en La Oliva?”*).  
    Por ello, se realiza una búsqueda filtrada en Elasticsearch para obtener un conjunto de
    títulos representativos dentro de la categoría detectada.

    Se devuelven hasta 8 resultados aleatorios para ofrecer variedad en las sugerencias.

    :param categoria_encontrada:
        Categoría detectada en la consulta del usuario (por ejemplo: ``'playa'``, 
        ``'pueblo'``, ``'evento'``).  
        Este valor se utiliza como filtro ``term`` sobre el campo ``categoria`` en Elasticsearch.
    :type categoria_encontrada: str

    :param Elastic_client:
        Cliente asíncrono de Elasticsearch utilizado para realizar la búsqueda.  
        Debe ser una instancia de :class:`elasticsearch.AsyncElasticsearch`.
    :type Elastic_client: AsyncElasticsearch

    :param index_name_elastic:
        Nombre del índice de Elasticsearch donde se realizará la búsqueda.  
        Normalmente tiene el formato ``'la_oliva_<idioma>'``.
    :type index_name_elastic: str

    :param score:
        Puntuación o medida de similitud asociada a la consulta actual.  
        Se conserva para análisis o métricas posteriores.
    :type score: float

    :raises Exception:
        Si ocurre un error durante la búsqueda o la generación del listado de opciones.

    :returns:
        Un diccionario con los resultados de la búsqueda por categoría.  
        Contiene las siguientes claves:

        - **RAG_behaviour** (*str*) - comportamiento del sistema, siempre ``"Cat_no_objeto"`` en este caso.  
        - **opciones** (*list[str]*) - lista de títulos seleccionados aleatoriamente (hasta 8).  
        - **categoria** (*str*) - categoría detectada usada como filtro.  
        - **len_categoria** (*int*) - número total de resultados devueltos por Elasticsearch.  
        - **json_payload** (*None*) - no se utiliza en este caso.  
        - **score** (*float*) - puntuación de similitud de la consulta.

        Si no se encuentran resultados, la lista de opciones puede estar vacía.
    :rtype: dict

    :example:

        >>> result = await caso4_categoria_sin_objeto(
        ...     categoria_encontrada="playa",
        ...     Elastic_client=es_client,
        ...     index_name_elastic="la_oliva_esp",
        ...     score=0.72
        ... )
        CASO 4: Categoria encontrada sin objeto cacheado
        >>> result["RAG_behaviour"]
        'Cat_no_objeto'
        >>> result["opciones"][:3]
        ['Playa del Moro', 'Playa del Castillo', 'Playa de Corralejo']
        >>> result["len_categoria"]
        15
    """

    try:
        print("CASO 4: Categoria encontrada sin objeto cacheado")
        # Busqueda en Elastic con filtro por categoria (Generalmente, pregunta exploratoria)
        resultado_Elastic_con_categoria = await busqueda_por_categoria_elastic(Elastic_client=Elastic_client,
                                                                                index_name=index_name_elastic,
                                                                                categoria_encontrada=categoria_encontrada
                                                                                )
        
        numero_titulos = len(resultado_Elastic_con_categoria)

        if numero_titulos >= 8:
            opciones_mostradas = 8
        else:
            opciones_mostradas = numero_titulos

        random_8_titulos = random.sample(resultado_Elastic_con_categoria, opciones_mostradas)

        return {
            "RAG_behaviour": "Cat_no_objeto",
            "opciones": random_8_titulos,
            "categoria": categoria_encontrada,
            "len_categoria" : numero_titulos,
            "json_payload": None,
            # Se guarda el score para posterior analisis de la similitud del coseno de las consultas
            "score": score
        }
    except Exception as e:
        raise Exception(f"[Caso 4] Error: {e}")

async def caso5_keyword(titulos, keyword,score):

    """
    Gestiona el **Caso 5** del flujo RAG:  
    cuando la búsqueda se basa en una **palabra clave específica** detectada en la consulta.

    Este caso corresponde al escenario de recuperación de resultados por coincidencia 
    directa en el campo ``keywords`` de Elasticsearch.  
    Se utiliza típicamente cuando el usuario menciona un término concreto
    (por ejemplo: *“surf”*, *“castillos”*, *“festivales”*) y el sistema obtiene
    documentos asociados a esa palabra clave.

    :param titulos:
        Lista de títulos de documentos devueltos por la búsqueda en Elasticsearch.  
        Representan los elementos relacionados con la palabra clave detectada.
    :type titulos: list[str]

    :param keyword:
        Palabra clave (keyword) utilizada para la búsqueda.  
        Se incluye en la respuesta para trazabilidad y análisis posteriores.
    :type keyword: str

    :param score:
        Puntuación de similitud o confianza asociada a la consulta.  
        Aunque no interviene directamente en la búsqueda por keyword, 
        se mantiene para coherencia con los demás casos RAG.
    :type score: float

    :raises Exception:
        Si ocurre un error durante la generación o el retorno de la respuesta.

    :returns:
        Un diccionario con la información estructurada del caso de búsqueda por keyword.  
        Contiene las siguientes claves:

        - **RAG_behaviour** (*str*) - comportamiento del sistema, siempre ``"Keyword"`` en este caso.  
        - **opciones** (*list[str]*) - lista de títulos de documentos relacionados con la keyword.  
        - **json_payload** (*None*) - no se usa en este contexto.  
        - **keyword** (*str*) - palabra clave utilizada en la búsqueda.  
        - **score** (*float*) - puntuación asociada a la consulta actual.

    :rtype: dict

    :example:

        >>> titulos = ["Escuela de Surf Corralejo", "Playa del Castillo", "Festival del Mar"]
        >>> result = await caso5_keyword(titulos, keyword="surf", score=0.85)
        CASO 6: Búsqueda por palabra clave
        >>> result["RAG_behaviour"]
        'Keyword'
        >>> result["opciones"]
        ['Escuela de Surf Corralejo', 'Playa del Castillo', 'Festival del Mar']
    """

    try:
        print("CASO 6: Búsqueda por palabra clave")

        return {
            "RAG_behaviour": "Keyword",
            "opciones": titulos,
            "json_payload": None,
            "keyword": keyword,
            "score": score
        }

    except Exception as e:
        raise Exception(f"[Caso 6] Error en búsqueda por keyword: {e}")
       
async def caso6_conversacional(score, idioma:str):

    """
    Gestiona el **Caso 6** del flujo RAG:  
    cuando **no existe ningún contexto o resultado relevante**, y el sistema 
    debe mantener una conversación breve dentro del dominio del municipio de La Oliva.

    Este caso actúa como **fallback conversacional**, es decir, cuando las consultas 
    del usuario no coinciden con documentos, categorías ni keywords existentes, 
    pero siguen estando relacionadas con el contexto general del municipio.  
    Se genera una instrucción lingüística adaptada al idioma del usuario para guiar 
    la respuesta del modelo generativo.

    :param score:
        Puntuación de similitud de la última consulta procesada.  
        Se incluye por coherencia con los demás casos del flujo RAG.
    :type score: float

    :param idioma:
        Idioma de la conversación, validado previamente mediante :func:`validador_idioma`.  
        Se usa para seleccionar la instrucción de diálogo adecuada.  
        Valores aceptados: ``'esp'``, ``'ing'``, ``'fra'``, ``'ale'``.
    :type idioma: str

    :raises Exception:
        Si ocurre un error durante la construcción del objeto de retorno.

    :returns:
        Un diccionario estructurado con las instrucciones del modo conversacional.  
        Contiene las siguientes claves:

        - **RAG_behaviour** (*str*) - comportamiento del sistema, siempre ``"Conversacional"``.  
        - **opciones** (*None*) - no se proporcionan opciones en este modo.  
        - **json_payload** (*dict*) - instrucción generada en el idioma correspondiente, 
          orientada a mantener una conversación breve dentro del contexto de *La Oliva*.  
        - **score** (*float*) - puntuación de similitud de la última consulta.  

    :rtype: dict

    :example:

        >>> result = await caso6_conversacional(score=0.2, idioma="esp")
        CASO 6: Conversa sin contexto
        >>> result["RAG_behaviour"]
        'Conversacional'
        >>> result["json_payload"]["instruccion"]
        'Conversa escuetamente con el usuario siempre y cuando la pregunta este en el contexto del Muncipio de la Oliva y sus pueblos.'
    """

    if idioma == 'esp':
        instruccion = "Conversa escuetamente con el usuario siempre y cuando la pregunta este en el contexto del Muncipio de la Oliva y sus pueblos."
    elif idioma == 'ing':
        instruccion = "Converse briefly with the user as long as the question is in the context of the Municipality of La Oliva and its towns."
    elif idioma == 'ale':
        instruccion = "Führen Sie ein kurzes Gespräch mit dem Benutzer, solange die Frage im Kontext der Gemeinde La Oliva und ihrer Städte steht."
    else:  # 'fra'
        instruccion = "Conversez brièvement avec l'utilisateur tant que la question se situe dans le contexte de la municipalité de La Oliva et de ses villes."

    try:
        print("CASO 6: Conversa sin contexto")
        return {
            "RAG_behaviour": "Conversacional",
            "opciones": None,
            "json_payload": {'instruccion': instruccion},
            # Se guarda el score para posterior analisis de la similitud del coseno de las consultas
            "score": score
        }
    except Exception as e:
        raise Exception(f"[Caso 5] Error: {e}")

def extraccion_campo_objeto_cacheado(consulta: str, contexto: dict, idioma:str):
    
    """
    Extrae directamente un campo específico del objeto cacheado según la palabra clave
    proporcionada en la consulta del usuario.

    Esta función se utiliza principalmente cuando el usuario selecciona una opción mediante un botón
    en la interfaz (por ejemplo: *"historia"*, *"playas"*, *"ubicación"*, etc.). El texto del botón
    se interpreta como una consulta, y la función identifica qué campo del objeto cacheado de Redis
    corresponde a esa palabra clave, adaptándose al idioma y a la categoría del objeto.

    Dependiendo del idioma y la categoría (por ejemplo, *pueblo*, *playa*, *evento*, *natural*, etc.),
    la función utiliza un diccionario interno que mapea las palabras clave relevantes a sus valores
    dentro del objeto cacheado.

    ---
    **Flujo general:**
      1. Normaliza la consulta eliminando acentos y pasando a minúsculas.
      2. Detecta el idioma y la categoría del objeto cacheado.
      3. Busca una coincidencia entre la palabra clave introducida y las claves del diccionario
         de correspondencia según idioma y categoría.
      4. Devuelve el contenido asociado a esa palabra clave si existe.

    ---
    :param consulta:
        Texto introducido por el usuario (normalmente proveniente de un botón de la interfaz),
        como "historia", "playas" o "ubicación".

    :type consulta: str

    :param contexto:
        Diccionario que representa el objeto cacheado en Redis, que contiene los campos
        informativos del elemento (por ejemplo, historia, playas, eventos, etc.), así como
        la categoría (`"categoria"`) del objeto.

    :type contexto: dict

    :param idioma:
        Código de idioma (`'esp'`, `'ing'`, `'fra'`, `'ale'`).
        Se valida y normaliza mediante `validador_idioma()`.

    :type idioma: str

    :returns:
        Si se detecta correctamente un campo:
        .. code-block:: python

            {
                "role": "system",
                "content": "Contenido del campo solicitado (texto o descripción)"
            }

        Si el campo no tiene contenido:
            `"NO_HAY_CONTENIDO"`

        Si no se encuentra una palabra clave coincidente:
            `"NO_HAY_PALABRA_CLAVE"`

    :rtype: dict | str

    :raises Exception:
        - Si no se encuentra la categoría en el contexto.
        - Si el idioma no es válido o no tiene correspondencias definidas.
        - Si ocurre un error durante la extracción o la búsqueda de la palabra clave.

    ---
    :example:

        >>> consulta = "historia"
        >>> contexto = {
        ...     "categoria": "pueblo",
        ...     "historia": "Corralejo fue un antiguo pueblo pesquero...",
        ...     "informacion general": "Localidad costera de Fuerteventura...",
        ...     "idioma": "esp"
        ... }
        >>> extraccion_campo_objeto_cacheado(consulta, contexto, "esp")
        {
            "role": "system",
            "content": "Corralejo fue un antiguo pueblo pesquero..."
        }

    """

    idioma = validador_idioma(idioma)

    try:
        def normalizar(texto):
            texto = unicodedata.normalize("NFD", texto)
            texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")  # elimina acentos
            return texto.lower().strip()

        consulta_norm = normalizar(consulta)
        categoria = contexto.get("categoria").lower().strip()
        if not categoria:
            raise Exception("No se ha encontrado la categoría en el contexto.")
         
        palabras_clave_dict = {
            'pueblo':{
                'esp' : {
                            "informacion general": contexto.get("informacion general"),
                            "historia": contexto.get("historia"),
                            "oferta gastronomica": contexto.get("oferta gastronomica"),
                            "recomendaciones": contexto.get("recomendaciones"),
                            "ubicacion": contexto.get("ubicacion"),
                            "playas": contexto.get("playas"),
                            "eventos": contexto.get("eventos"),
                            "arquitectura": contexto.get("arquitectura"),
                            "parajes naturales": contexto.get("parajes naturales"),
                            "informacion turistica": contexto.get("informacion turistica"),              
                        },
                'ing' : {
                            "general information": contexto.get("informacion general"),
                            "history": contexto.get("historia"),
                            "gastronomic offer": contexto.get("oferta gastronomica"),
                            "recommendations": contexto.get("recomendaciones"),
                            "location": contexto.get("ubicacion"),
                            "beaches": contexto.get("playas"),
                            "events": contexto.get("eventos"),
                            "architecture": contexto.get("arquitectura"),
                            "natural settings": contexto.get("parajes naturales"),
                            "tourist information": contexto.get("informacion turistica"),              
                        },
                'fra' : {
                            "informations générales": contexto.get("informacion general"),
                            "histoire": contexto.get("historia"),
                            "offre gastronomique": contexto.get("oferta gastronomica"),
                            "recommandations": contexto.get("recomendaciones"),
                            "emplacement": contexto.get("ubicacion"),
                            "plages": contexto.get("playas"),
                            "événements": contexto.get("eventos"),
                            "architecture": contexto.get("arquitectura"),
                            "sites naturels": contexto.get("parajes naturales"),
                            "informations touristiques": contexto.get("informacion turistica"),              
                        },
                'ale' : {
                            "allgemeine informationen": contexto.get("informacion general"),
                            "geschichte": contexto.get("historia"),
                            "gastronomisches angebot": contexto.get("oferta gastronomica"),
                            "empfehlungen": contexto.get("recomendaciones"),
                            "standort": contexto.get("ubicacion"),
                            "strände": contexto.get("playas"),
                            "veranstaltungen": contexto.get("eventos"),
                            "architektur": contexto.get("arquitectura"),
                            "natürliche umgebungen": contexto.get("parajes naturales"),
                            "touristische informationen": contexto.get("informacion turistica"),              
                        },
            },
            'playa':{

                'esp': {
                            "informacion general": contexto.get("informacion general"),
                            
                            "duchas": contexto.get("duchas"),
                            "restauracion en la playa": contexto.get("restauracion en la playa"),
                            "accesible minusvalidos": contexto.get("accesible minusvalidos"),
                            "peligrosidad playa": contexto.get("peligrosidad playa"),
                            "parking": contexto.get("parking"),
                            "ubicacion": contexto.get("ubicacion"),
                        },
                'ing': {
                            "general information": contexto.get("informacion general"),
                            
                            "showers": contexto.get("duchas"),
                            "beach restauration": contexto.get("restauracion en la playa"),
                            "disabled accessible": contexto.get("accesible minusvalidos"),
                            "beach hazards": contexto.get("peligrosidad playa"),
                            "parking": contexto.get("parking"),
                            "location": contexto.get("ubicacion"),
                        },
                'fra': {
                            "informations générales": contexto.get("informacion general"),
                            
                            "douches": contexto.get("duchas"),
                            "restauration sur la plage": contexto.get("restauracion en la playa"),
                            "accessible aux handicapés": contexto.get("accesible minusvalidos"),
                            "dangerosité de la plage": contexto.get("peligrosidad playa"),
                            "parking": contexto.get("parking"),
                            "emplacement": contexto.get("ubicacion"),
                        },
                'ale': {
                            "allgemeine informationen": contexto.get("informacion general"),
                            
                            "duschen": contexto.get("duchas"),
                            "strand restauration": contexto.get("restauracion en la playa"),
                            "behindertengerecht": contexto.get("accesible minusvalidos"),
                            "strandgefahren": contexto.get("peligrosidad playa"),
                            "parking": contexto.get("parking"),
                            "standort": contexto.get("ubicacion"),
                        },
            },
            'evento': {
                'esp': {
                            "informacion general": contexto.get("informacion general"),
                            "historia": contexto.get("historia"),
                            "precio entrada": contexto.get("precio entrada"),
                            "mes": contexto.get("mes"),
                            "web": contexto.get("web"),
                            "ubicacion": contexto.get("ubicacion"),
                        },
                'ing': {
                            "general information": contexto.get("informacion general"),
                            "history": contexto.get("historia"),
                            "entry price": contexto.get("precio entrada"),
                            "month": contexto.get("mes"),
                            "web": contexto.get("web"),
                            "location": contexto.get("ubicacion"),
                        },
                'fra': {
                            "informations générales": contexto.get("informacion general"),
                            "histoire": contexto.get("historia"),
                            "prix d'entrée": contexto.get("precio entrada"),
                            "mois": contexto.get("mes"),
                            "web": contexto.get("web"),
                            "emplacement": contexto.get("ubicacion"),
                        },
                'ale': {
                            "allgemeine informationen": contexto.get("informacion general"),
                            "geschichte": contexto.get("historia"),
                            "eintrittspreis": contexto.get("precio entrada"),
                            "monat": contexto.get("mes"),
                            "web": contexto.get("web"),
                            "standort": contexto.get("ubicacion"),
                        },
            },
            'arq':{

                'esp': {
                            "informacion general": contexto.get("informacion general"),
                            "historia": contexto.get("historia"),
                            "precio entrada": contexto.get("precio entrada"),
                            "horario": contexto.get("horario"),
                            "parking": contexto.get("parking"),
                            "ubicacion": contexto.get("ubicacion"),
                        },
                'ing': {
                            "general information": contexto.get("informacion general"),
                            "history": contexto.get("historia"),
                            "entry price": contexto.get("precio entrada"),
                            "schedule": contexto.get("horario"),
                            "parking": contexto.get("parking"),
                            "location": contexto.get("ubicacion"),
                        },
                'fra': {
                            "informations générales": contexto.get("informacion general"),
                            "histoire": contexto.get("historia"),
                            "prix d'entrée": contexto.get("precio entrada"),
                            "horaire": contexto.get("horario"),
                            "parking": contexto.get("parking"),
                            "emplacement": contexto.get("ubicacion"),
                        },
                'ale': {
                            "allgemeine informationen": contexto.get("informacion general"),
                            "geschichte": contexto.get("historia"),
                            "eintrittspreis": contexto.get("precio entrada"),
                            "fahrplan": contexto.get("horario"),
                            "parking": contexto.get("parking"),
                            "standort": contexto.get("ubicacion"),
                        },
            },
            'natural' : {
                'esp': {
                        "informacion general": contexto.get("informacion general"),
                        "origen geologico": contexto.get("origen geologico"),
                        "restauracion dentro del paraje": contexto.get("restauracion dentro del paraje"),
                        "oficina de informacion": contexto.get("oficina de informacion"),
                        "parking": contexto.get("parking"),
                        "ubicacion": contexto.get("ubicacion"),
                    },
                'ing': {
                        "general information": contexto.get("informacion general"),
                        "geological origin": contexto.get("origen geologico"),
                        "restoration within the area": contexto.get("restauracion dentro del paraje"),
                        "information office": contexto.get("oficina de informacion"),
                        "parking": contexto.get("parking"),
                        "location": contexto.get("ubicacion"),
                    },
                'fra': {
                        "informations générales": contexto.get("informacion general"),
                        "origine géologique": contexto.get("origen geologico"),
                        "restauration dans la zone": contexto.get("restauracion dentro del paraje"),
                        "bureau d'information": contexto.get("oficina de informacion"),
                        "parking": contexto.get("parking"),
                        "emplacement": contexto.get("ubicacion"),
                    },
                'ale': {
                        "allgemeine informationen": contexto.get("informacion general"),
                        "geologischer ursprung": contexto.get("origen geologico"),
                        "restauration im gebiet": contexto.get("restauracion dentro del paraje"),
                        "informationsbüro": contexto.get("oficina de informacion"),
                        "parking": contexto.get("parking"),
                        "standort": contexto.get("ubicacion"),
                    },
            },
            'municipio': {
                'esp': {
                            "informacion general": contexto.get("informacion general"),
                            "historia": contexto.get("historia"),
                            "oferta gastronomica": contexto.get("oferta gastronomica"),
                            "recomendaciones": contexto.get("recomendaciones"),
                            "ubicacion": contexto.get("ubicacion"),
                        },
                'ing': {
                            "general information": contexto.get("informacion general"),
                            "history": contexto.get("historia"),
                            "gastronomic offer": contexto.get("oferta gastronomica"),
                            "recommendations": contexto.get("recomendaciones"),
                            "location": contexto.get("ubicacion"),
                        },
                'fra': {
                            "informations générales": contexto.get("informacion general"),
                            "histoire": contexto.get("historia"),
                            "offre gastronomique": contexto.get("oferta gastronomica"),
                            "recommandations": contexto.get("recomendaciones"),
                            "emplacement": contexto.get("ubicacion"),
                        },
                'ale': {
                            "allgemeine informationen": contexto.get("informacion general"),
                            "geschichte": contexto.get("historia"),
                            "gastronomisches angebot": contexto.get("oferta gastronomica"),
                            "empfehlungen": contexto.get("recomendaciones"),
                            "standort": contexto.get("ubicacion"),
                        },
            }
        }
        palabras_clave_dict = palabras_clave_dict[categoria][idioma]

        # === DETECCIÓN DE LA PALABRA CLAVE ===
        palabra_detectada = next(
            (clave for clave in palabras_clave_dict.keys() if clave in consulta_norm),
            None
        )

        if palabra_detectada:
            contenido_campo = palabras_clave_dict.get(palabra_detectada)

            if not contenido_campo:
                print(f"⚠️ Campo '{palabra_detectada}' está vacío en el objeto cacheado.")
                return "NO_HAY_CONTENIDO"


            print(f"✅ Campo '{palabra_detectada}' detectado en la categoria del objeto cacheado ({categoria}).")
            return {
                "role": "system",
                "content": contenido_campo
            }

        # --- Si no coincide directamente ---
        print(f"❌ No se encontró coincidencia para '{consulta_norm}' en la categoría '{categoria}'.")
        
        return "NO_HAY_PALABRA_CLAVE"

    except Exception as e:
        raise Exception(f"Error en la extracción del campo objeto cacheado: {e}")

async def orquestador_RAG(query_embedding, qdrant_client, redis_client, session_id, consulta, Elastic_client, idioma,  index_name_elastic: str ='la_oliva', index_name_qdrant: str ='LA_OLIVA') -> dict:
   
    """
    Orquesta el flujo completo del sistema **RAG (Retrieval-Augmented Generation)**, 
    combinando resultados de **Qdrant**, **Elasticsearch** y **Redis** para determinar 
    la mejor estrategia de respuesta.

    Esta función implementa la **lógica de decisión central** del asistente:  
    analiza la consulta del usuario y selecciona uno de los seis casos posibles 
    del flujo RAG según los resultados encontrados:

        1. **Retrieval (Qdrant / Elastic match alto)** → respuesta directa.  
        2. **Cache (Redis)** → uso de contexto almacenado previamente.  
        3. **Validación (Elastic títulos)** → ofrecer opciones de elección.  
        4. **Categoría sin objeto** → mostrar elementos de una categoría general.  
        5. **Keyword match** → listar resultados por palabra clave.  
        6. **Conversacional** → sin contexto, modo diálogo guiado por idioma.

    :param query_embedding:
        Vector de embeddings de la consulta generada por el modelo de embeddings.  
        Utilizado para buscar similitudes en Qdrant.
    :type query_embedding: list[float]

    :param qdrant_client:
        Cliente de Qdrant utilizado para realizar búsquedas vectoriales.  
        Debe ser una instancia de :class:`qdrant_client.QdrantClient`.
    :type qdrant_client: QdrantClient

    :param redis_client:
        Cliente asíncrono de Redis utilizado para acceder y gestionar el contexto cacheado.  
        Debe ser una instancia de :class:`redis.asyncio.Redis` o compatible.
    :type redis_client: redis.asyncio.Redis

    :param session_id:
        Identificador único de la sesión actual del usuario.  
        Se usa para recuperar o actualizar el contexto en Redis.
    :type session_id: str

    :param consulta:
        Texto de la consulta natural introducida por el usuario.  
        Se utiliza para búsquedas directas y detección de categoría o keywords.
    :type consulta: str

    :param Elastic_client:
        Cliente asíncrono de Elasticsearch.  
        Utilizado para búsquedas semánticas, exactas y por palabra clave.
    :type Elastic_client: elasticsearch.AsyncElasticsearch

    :param idioma:
        Idioma en el que se ejecuta la búsqueda y generación de respuesta.  
        Afecta tanto a los índices consultados como al comportamiento del caso conversacional.
    :type idioma: str

    :param index_name_elastic:
        Nombre base del índice de Elasticsearch.  
        El idioma se concatena automáticamente para formar el índice completo 
        (por ejemplo: ``'la_oliva_esp'``).
    :type index_name_elastic: str, optional

    :param index_name_qdrant:
        Nombre base de la colección de Qdrant.  
        El idioma se concatena automáticamente para formar el nombre completo 
        (por ejemplo: ``'LA_OLIVA_ing'``).
    :type index_name_qdrant: str, optional

    :raises Exception:
        - Si alguna consulta a Elastic, Qdrant o Redis falla.  
        - Si se produce un error en la extracción de títulos o la detección de categoría.

    :returns:
        Un diccionario con el resultado del caso RAG seleccionado, que contiene:
        
        - **RAG_behaviour** (*str*) – tipo de caso activado (``Retrieval``, ``Cache``, ``Validacion``, etc.).  
        - **json_payload** (*dict | None*) – datos estructurados del contexto o instrucción.  
        - **opciones** (*list | None*) – lista de elementos o botones para interacción.  
        - **score** (*float*) – puntuación de similitud o confianza del resultado.

        El contenido exacto depende del caso aplicado.
    :rtype: dict

    :example:

        >>> result = await orquestador_RAG(
        ...     query_embedding=embedding,
        ...     qdrant_client=qdrant,
        ...     redis_client=redis,
        ...     session_id="user_123",
        ...     consulta="Cuéntame la historia de Corralejo",
        ...     Elastic_client=elastic,
        ...     idioma="esp"
        ... )
        ✅ CASO 1: Contexto encontrado en Qdrant con alta similitud
        >>> result["RAG_behaviour"]
        'Retrieval'
        >>> result["score"]
        0.87
    """


    # Consulta en Qdrant 
    top1, score = await consulta_qdrant_embedding(qdrant_client=qdrant_client, query_embedding=query_embedding, idioma=idioma, nombre_coleccion=index_name_qdrant)
    # Consultas Elastic Search
    try:
        titulo_elastic = await consulta_titulo_elastic(Elastic_client=Elastic_client, user_input=consulta, idioma=idioma, index_name=index_name_elastic)

    except Exception as e:
        raise Exception(f"[Elastic] Error en la busqueda por titulo: {e}")
    try:
        resultado_Elastic = await busqueda_por_consulta_ElasticS(Elastic_client=Elastic_client, user_input=consulta, idioma=idioma, index_name=index_name_elastic )
    except Exception as e:
        raise Exception(f"[Elastic] Error en la busqueda por consulta: {e}")
    try:
        titulos_keyword, keyword_matched = await busqueda_por_keyword_ElasticS(Elastic_client=Elastic_client, consulta=consulta, idioma=idioma , index_name=index_name_elastic)
    except Exception as e:
        raise Exception(f"[Elastic] Error en la busqueda por keyword: {e}")
    # ---- Deteccion de categoria
    try:
        categoria_encontrada = await deteccion_categoria_ElasticS(user_input=consulta, idioma=idioma) 
    except Exception as e:
        raise Exception(f"[Elastic] Error en deteccion de categoria: {e}")

    try:
        titulos_por_consulta = ""
        if resultado_Elastic and "hits" in resultado_Elastic and "hits" in resultado_Elastic["hits"]:
            # Solo se extraen 3 titulos para validar los titulos
            titulos_lst = [hit["_source"].get("titulo") for hit in resultado_Elastic["hits"]["hits"]][0:3]
            titulos_por_consulta = titulos_lst
    except Exception as e:
        raise Exception(f"Error al extraer titulos de Elastic Search: {e}")
    
    # Se cachea el objeto de Redis para controla el flujo RAG
    objeto_cacheado = await recuperar_objeto_redis(redis_client, session_id)

    
    # ---- Caso 1: Alto umbral de similitud o titulo exacto en Elastic --- BOTONES
    if titulo_elastic or (top1 and score >= 0.8):
        return await caso1_retrieval(titulo_elastic,top1,score, idioma)  
    
    # ---- Caso 2: Objeto cacheado en Redis
    if objeto_cacheado:
        return await caso2_cache(objeto_cacheado, score)
    
    # ---- Caso 5: Búsqueda por palabra clave ---- BOTONES
    if keyword_matched:

        resultado_keyword = await caso5_keyword(titulos_keyword, keyword_matched, score)

        return resultado_keyword
    
    # ---- Caso 4: Categoria encontrada sin cache ---- --- BOTONES
    if categoria_encontrada and objeto_cacheado is None:
        return await caso4_categoria_sin_objeto(categoria_encontrada, Elastic_client,index_name_elastic, score)

    # ---- Caso 3: Validacion de titulos ----- BOTONES
    if titulos_por_consulta:
        return await caso3_validacion(titulos_por_consulta,objeto_cacheado, score)   
    
    # ---- Caso 6: Conversar sin contexto
    return await caso6_conversacional(score=score, idioma=idioma)