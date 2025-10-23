import unittest
from API_FastAPI.funciones_ollama import extraccion_campo_objeto_cacheado

class TestFuncionesOllama(unittest.TestCase):

    def test_extraccion_campo_objeto_cacheado(self):
        contexto = {
            "categoria": "natural",
            "informacion general": "Es un paraje natural protegido.",
            "origen geologico": "Arena de origen marino."
        }
        result = extraccion_campo_objeto_cacheado("origen geologico", contexto)
        self.assertIsInstance(result, dict)
        self.assertEqual(result["role"], "system")
        self.assertEqual(result["content"], "Arena de origen marino.")

        result_no_match = extraccion_campo_objeto_cacheado("flora", contexto)
        self.assertEqual(result_no_match, "NO_HAY_PALABRA_CLAVE")

if __name__ == "__main__":
    unittest.main()
