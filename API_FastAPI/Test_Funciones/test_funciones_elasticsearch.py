import unittest
import asyncio
from API_FastAPI.funciones_elasticsearch import deteccion_categoria_ElasticS

class TestFuncionesElastic(unittest.IsolatedAsyncioTestCase):

    async def test_deteccion_categoria(self):
        result = await deteccion_categoria_ElasticS("Que pueblos conoces?")
        self.assertEqual(result, "pueblo")

        result = await deteccion_categoria_ElasticS("Quiero visitar un parque natural")
        self.assertEqual(result, "natural")

        result = await deteccion_categoria_ElasticS("Estoy interesado en las playas")
        self.assertEqual(result, "playa")

        result2 = await deteccion_categoria_ElasticS("Eventos en Corralejo")
        self.assertEqual(result2, "evento")

        result3 = await deteccion_categoria_ElasticS("Restaurantes")
        self.assertIsNone(result3)

if __name__ == "__main__":
    unittest.main()
