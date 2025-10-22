import gradio as gr
import requests
import httpx
import json
import uuid

# ======================================================
# CONFIGURACIÓN INICIAL
# ======================================================
SESSION_ID = str(uuid.uuid4())
ENDPOINT = "http://localhost:8000/olviaAI_STREAM_es"


# ======================================================
# FUNCIÓN DE STREAMING DE RESPUESTA
# ======================================================
def stream_response(message, user_id, history):
    payload = {"consulta": message, "user_id": user_id}

    try:
        with httpx.stream("POST", ENDPOINT, json=payload, timeout=None) as response:
            
            response.raise_for_status()

            full_reply = ""
            last_buttons = None  # Guardamos los últimos botones enviados
            history = history + [{"role": "user", "content": message}]

            for line in response.iter_lines():
                if not line:
                    continue

                try:
                    data = json.loads(line)
                    msg = data.get("message", {})
                    content = msg.get("content", "")
                    tipo = msg.get("type", "texto")

                    # ======================================================
                    # BOTONES → Guardamos pero no mostramos aún
                    # ======================================================
                    if tipo == "seleccion_categoria" or tipo == "seleccion_entidad":
                        info = json.loads(content)
                        texto = info.get("texto", "")
                        botones = info.get("opciones", [])
                        print('BOTONES:',botones)

                        # Almacenamos para mostrar al final del stream
                        last_buttons = {"texto": texto, "opciones": botones}
                        continue
                    
                    # ======================================================
                    # TEXTO DEL MODELO → streaming normal
                    # ======================================================
                    if content:
                        full_reply += content
                        temp_history = history + [{"role": "assistant", "content": full_reply}]
                        yield temp_history, "", gr.update(visible=False)

                except Exception as e:
                    print(f"⚠️ Error parseando chunk: {e}")

            # ======================================================
            # FINAL DEL STREAM (mostrar texto y últimos botones)
            # ======================================================
            if full_reply:
                history = history + [{"role": "assistant", "content": full_reply}]
            elif not last_buttons:
                history = history + [{"role": "assistant", "content": "⚠️ La API no devolvió respuesta."}]

            # Mostrar los últimos botones (solo una vez)
            if last_buttons:
                texto = last_buttons.get("texto", "")
                opciones = last_buttons.get("opciones", [])
                if texto:
                    history = history + [{"role": "assistant", "content": texto}]
                yield history, "", gr.update(visible=True, choices=opciones)
            else:
                yield history, "", gr.update(visible=False)

    except Exception as e:
        history = history + [{"role": "assistant", "content": f"❌ Error al conectar con la API: {str(e)}"}]
        yield history, "", gr.update(visible=False)



# ======================================================
# FUNCIÓN AL PULSAR UN BOTÓN
# ======================================================
def opcion_elegida(eleccion, user_id, history):
    """
    Se ejecuta cuando el usuario pulsa un botón de selección.
    Reenvía esa opción como si fuera una nueva consulta.
    """

    if not eleccion:
        return history, "", gr.update(visible=False)
    
    me_interesa_lst = ['historia', 'informacion general', 'oferta gastronomica']
    # Modificar arquitectura ---> arquitecturas o pensar un nombre mejor.
    enumera_lst = ['recomendaciones','playas', 'eventos','arquitectura', 'parajes naturales']
    facilitame_lst = ['ubicacion']

    if eleccion in me_interesa_lst:
        eleccion_contextual = f"Me interesa la {eleccion.lower()}"
    elif eleccion in enumera_lst:
        eleccion_contextual = f"Enumerame las {eleccion.lower()}"
    elif eleccion in facilitame_lst:
        eleccion_contextual = f"Facilitame la {eleccion.lower()}"
    else:
        # Los titulos son identicos, para que hagan el retrieval sin problema
        eleccion_contextual = eleccion


    # Formatear la eleccion para que se envie una frase mas contextual en funcion de cada categoria.
    
    # Reutilizamos la función principal de stream
    for update in stream_response(eleccion_contextual, user_id, history):
        yield update


# ======================================================
# INTERFAZ DE USUARIO
# ======================================================
with gr.Blocks(theme=gr.themes.Soft(), title="Chat OlivIA 🌴") as demo:
    gr.Markdown("## 🏝️ Chatbot Turístico de La Oliva\nExplora Fuerteventura con OlivIA 🧭")

    user_id_box = gr.Textbox(label="👤 ID de usuario", value=SESSION_ID, interactive=False)
    chatbot_ui = gr.Chatbot(label="💬 Conversación", type="messages", height=450)
    msg = gr.Textbox(label="✍️ Escribe tu mensaje y presiona ENTER")

    # 🔹 Botonera dinámica (oculta por defecto)
    botones_opciones = gr.Radio(
        label="Selecciona una opción:",
        choices=[],
        visible=False,
        interactive=True
    )

    # 📩 Envío manual del usuario
    msg.submit(
        stream_response,
        [msg, user_id_box, chatbot_ui],
        [chatbot_ui, msg, botones_opciones]
    )

    # 📌 Cuando el usuario pulsa un botón
    botones_opciones.change(
        opcion_elegida,
        [botones_opciones, user_id_box, chatbot_ui],
        [chatbot_ui, msg, botones_opciones]
    )

    gr.Markdown("FastAPI + Qdrant + Elastic Search + Ollama + Gradio")

# ======================================================
# EJECUCIÓN LOCAL
# ======================================================
if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7861)
