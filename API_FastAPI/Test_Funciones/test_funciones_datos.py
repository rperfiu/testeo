import unittest
from API_FastAPI.funciones_datos import str_to_bool, bool_to_str, lista_bullet_points, excel_to_geojson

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

    def test_excel_to_geojson(self):
        path_excel = './API_FastAPI/datos/Datos_Chatbot_La_Oliva.xlsx'
        path_geojson = './API_FastAPI/datos/inventario_web.geojson'
        geojson_data = excel_to_geojson(path_excel, path_geojson)

        campos_pueblo = [
                    "resumen_informativo",
                    "historia",
                    "oferta_gastronomica",
                    "keywords",
                    "recomendaciones",
                    "informacion_turistica",
                    "playas_lst",
                    "eventos_lst",
                    "arquitectura_lst",
                    "parajes_lst"
                ]
        campos_playa = [
                    'resumen_informativo',
                    'duchas',
                    'restauracion_en_la_playa',
                    'parking',
                    'descripcion_parking',
                    'accesible_minusvalidos',
                    'playa_piedra',
                    'peligrosidad_playa',
                    'keywords'
                ]
        campos_evento = [
                    "resumen_informativo",
                    "historia",
                    "parking",
                    "descripcion_parking",
                    "precio_entrada",
                    "web",
                    "mes",
                    "horario",
                    "keywords"
                ]
        campos_arquitectura = [
                    "resumen_informativo",
                    "precio_entrada",
                    "horario",
                    "historia",
                    "parking",
                    "parking_descripcion",
                    "keywords"
                ]
        campos_paraje = [
                    "resumen_informativo",
                    "origen_geologico",
                    "precio_entrada",
                    "baños",
                    "parking",
                    "parking_descripcion",
                    "oficina_de_informacion",
                    "restauracion_dentro_del_paraje",
                    "keywords"
                ]

        for element in geojson_data['features']:

            props = element['properties']

            if props['categoria'] == 'pueblo':
                for campo in campos_pueblo:
                    self.assertIn(campo, props, f"Falta el campo '{campo}' en un pueblo")

            elif props['categoria'] == 'playa':
                for campo in campos_playa:
                    self.assertIn(campo, props, f"Falta el campo '{campo}' en un pueblo")

            elif props['categoria'] == 'evento':  
                for campo in campos_evento:
                    self.assertIn(campo, props, f"Falta el campo '{campo}' en un pueblo")
            
            elif props['categoria'] == 'arq':  
                for campo in campos_arquitectura:
                    self.assertIn(campo, props, f"Falta el campo '{campo}' en un pueblo")

            elif props['categoria'] == 'natural':  
                for campo in campos_paraje:
                    self.assertIn(campo, props, f"Falta el campo '{campo}' en un pueblo")
        
        # Existe la clave features
        self.assertIn('features', geojson_data)
        # Tipo de dato
        self.assertIsInstance(geojson_data['features'], list)
        self.assertGreater(len(geojson_data['features']), 0)

if __name__ == "__main__":
    unittest.main()
