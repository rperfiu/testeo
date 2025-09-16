import gradio as gr
import requests

ENDPOINT = "http://localhost:8000/olviaAI_STREAM_es"

# Lógica sencilla del chatbot (puedes reemplazarla por tu API o modelo)
def chatbot(message, history):
    try:
        # Enviar el mensaje del usuario a tu API
        response = requests.post(ENDPOINT, json={"consulta": message})
        
        if response.status_code == 200:
            data = response.json()
            # Suponiendo que tu API devuelve {"reply": "..."}
            return data.get("message", "⚠️ No se encontró respuesta en la API.")
        else:
            return f"⚠️ Error {response.status_code}: {response.text}"
    except Exception as e:
        return f"❌ Error al conectar con la API: {str(e)}"

# Interfaz de chatbot
demo = gr.ChatInterface(
    fn=chatbot,
    title="Prueba OlivIA",
    description="Chatbot rápido con Gradio para testear la app."
)

if __name__ == "__main__":
    demo.launch()