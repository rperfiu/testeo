import unittest
from API_FastAPI.funciones_datos import str_to_bool, bool_to_str, lista_bullet_points

class TestFuncionesDatos(unittest.TestCase):

    def test_str_to_bool(self):
        self.assertTrue(str_to_bool("si"))
        self.assertTrue(str_to_bool("Sí"))
        self.assertFalse(str_to_bool("no"))
        self.assertEqual(str_to_bool("test"), "test")
        self.assertTrue(str_to_bool("1"))
        self.assertFalse(str_to_bool("0"))

    def test_bool_to_str(self):
        self.assertEqual(bool_to_str(True), "sí")
        self.assertEqual(bool_to_str(False), "no")
        self.assertEqual(bool_to_str("otro"), "otro")

    def test_lista_bullet_points(self):
        lista = ["Playa", "Montaña"]
        esperado = "- Playa\n- Montaña"
        self.assertEqual(lista_bullet_points(lista), esperado)

        with self.assertRaises(Exception):
            lista_bullet_points("no_es_lista")

if __name__ == "__main__":
    unittest.main()
