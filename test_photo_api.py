import io
import sys
import types
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
from vision.schemas import PhotoAnalysis, Reponse


class PhotoEndpointTests(unittest.TestCase):
    def test_photo_returns_structured_analysis(self):
        agent = types.ModuleType("agent.agent")
        agent.ask_with_citations = lambda *args, **kwargs: ("", [], [], [], [])
        photo = types.ModuleType("vision.photo")
        photo.answer = lambda path, question: Reponse(
            analyse=PhotoAnalysis(equipement="incertain", elements_visibles=[],
                                  texte_lisible="", anomalies_visibles=[]),
            demande_clarification="Precisez la reference.")
        with patch.dict(sys.modules, {"agent.agent": agent, "vision.photo": photo}):
            import api
            with patch.object(api, "authenticate", return_value={"user": "test", "role": "technicien"}), \
                 patch.object(api, "set_role"):
                buffer = io.BytesIO()
                Image.new("RGB", (32, 32), "white").save(buffer, format="JPEG")
                response = TestClient(api.app).post(
                    "/analyze", data={"question": "Quelle reference ?"},
                    files={"photo": ("photo.jpg", buffer.getvalue(), "image/jpeg")})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["analyse"]["equipement"], "incertain")
                self.assertEqual(response.json()["demande_clarification"], "Precisez la reference.")


if __name__ == "__main__":
    unittest.main()
