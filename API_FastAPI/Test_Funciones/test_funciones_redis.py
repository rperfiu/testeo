import unittest
from API_FastAPI.funciones_redis import formateador_objeto_cacheado

class TestFuncionesRedis(unittest.TestCase):

    def test_formateador_objeto_cacheado_natural(self):
        objeto = {
            "titulo": "Dunas de Corralejo",
            "categoria": "natural",
            "resumen_informativo": "Parque Natural de las Dunas de Corralejo",
            "historia": None,
            "enlace_maps": "https://maps.google.com",
            "origen_geologico": "Arena blanca de origen marino",
            "restauracion_dentro_del_paraje": True,
            "oficina_de_informacion": False,
            "parking": "sí",
            "descripcion_parking": "Amplio aparcamiento gratuito"
        }

        resultado = formateador_objeto_cacheado(objeto)
        self.assertIn("origen geologico", resultado)
        self.assertIn("campos_interes", resultado)
        self.assertEqual(resultado["categoria"], "natural")

if __name__ == "__main__":
    unittest.main()
