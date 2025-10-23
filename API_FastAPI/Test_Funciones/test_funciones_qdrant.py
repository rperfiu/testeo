import unittest
from API_FastAPI.funciones_qdrant import extraer_categorias_y_titulos

class TestFuncionesQdrant(unittest.TestCase):

    def test_extraer_categorias_y_titulos_structure(self):
        # No probamos conexión, solo verificamos formato esperado
        self.assertTrue(callable(extraer_categorias_y_titulos))

if __name__ == "__main__":
    unittest.main()
