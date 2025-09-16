import random
import uuid
from locust import HttpUser, task, between, tag


QUERIES = [
    "¿Dónde se encuentran los hornos de cal de La Oliva?",
    "¿Qué importancia histórica tienen los molinos de Villaverde y cómo llegar?",
    "¿Cuáles son los mejores miradores cerca del Malpaís de La Arena?",
    "¿Cuantos pueblos tiene el municipio de la oliva?"
]


class ApiUser(HttpUser):
    host = "http://127.0.0.1:8000"
    # Tiempo de espera entre acciones para simular think-time de usuario
    wait_time = between(0.5, 2.0)

    def on_start(self):
        # Cada usuario obtiene una cookie de sesión única
        self.session_id = uuid.uuid4().hex
        # Establecemos la cookie que la API espera
        self.client.cookies.set("session_id", self.session_id)

    @tag("chat")
    @task(1) # Peso de la tarea en el caso de que hubiera diversos endpoints para simular la navegacion
    def chat_semaphore(self):
        # Selecciona una consulta aleatoria por usuario
        consulta = random.choice(QUERIES)
        payload = {"consulta": consulta}

        # Nota: el endpoint limita la concurrencia con un semáforo global (1)
        # por lo que las peticiones se encolarán bajo alta carga.
        self.client.post(
            "/olviaAI_STREAM_es",
            json=payload,
            name="POST /olviaAI_STREAM_es",
            headers={"Content-Type": "application/json"},
            timeout=1000,
        )

