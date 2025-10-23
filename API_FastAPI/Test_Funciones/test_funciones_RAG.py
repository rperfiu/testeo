import unittest
from API_FastAPI.funciones_RAG import caso6_conversacional

class TestFuncionesRAG(unittest.IsolatedAsyncioTestCase):

    async def test_caso6_conversacional(self):
        result = await caso6_conversacional(0.5)
        self.assertEqual(result["RAG_behaviour"], "Conversacional")
        self.assertIn("json_payload", result)
        self.assertIn("instruccion", result["json_payload"])

if __name__ == "__main__":
    unittest.main()
