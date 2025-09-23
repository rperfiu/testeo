import gradio as gr
import requests
import json
import uuid

SESSION_ID = str(uuid.uuid4()) 
ENDPOINT = "http://localhost:8000/olviaAI_STREAM_es"

def chatbot(message, history):
    try:
        with requests.post(ENDPOINT, json={"consulta": message, "session_id": SESSION_ID}, stream=True) as response:
            response.raise_for_status()

            full_reply = ""
            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line.decode("utf-8"))
                        # Extraer el contenido parcial del chunk
                        content = data.get("message", {}).get("content", "")
                        if content:
                            full_reply += content
                            yield full_reply   # streaming incremental hacia Gradio
                    except Exception as e:
                        print(f"Error parseando chunk: {e}")

            # 👇 IMPORTANTE: asegurar que se devuelve algo al final
            if full_reply:
                yield full_reply
            else:
                yield "⚠️ La API no devolvió respuesta."

    except Exception as e:
        yield f"❌ Error al conectar con la API: {str(e)}"

# Interfaz con soporte de streaming
demo = gr.ChatInterface(
    fn=chatbot,
    title="Prueba OlivIA Stream",
    description="Stream de OlivIA"
)

if __name__ == "__main__":
    demo.launch()
