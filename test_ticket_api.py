import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient


class TicketApiTests(unittest.TestCase):
    def test_draft_and_decision_use_workflow(self):
        agent = types.ModuleType("agent.agent")
        agent.ask_with_citations = lambda *a, **k: ("", [], [], [], [])
        workflow_module = types.ModuleType("workflow_ticket")
        workflow = Mock()
        workflow_module.app = workflow
        draft = {"equipment_id": "P-101", "title": "Bruit", "description": "Bruit anormal"}
        workflow.invoke.side_effect = [
            {"__interrupt__": [SimpleNamespace(value={"brouillon": draft, "tickets_ouverts": []})]},
            {"resultat": {"id": 123}},
        ]
        workflow.get_state.return_value = SimpleNamespace(next=("approuver",))
        with patch.dict(sys.modules, {"agent.agent": agent, "workflow_ticket": workflow_module}):
            import api
            with patch.object(api, "authenticate", return_value={"user": "tech1", "role": "technicien"}), \
                 patch.object(api, "set_role"):
                client = TestClient(api.app)
                response = client.post("/ticket-drafts", json={"equipment_id": "P-101", "probleme": "Bruit"})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["brouillon"], draft)
                decision = client.post(f"/ticket-drafts/{response.json()['draft_id']}/decision",
                                       json={"decision": "oui"})
                self.assertEqual(decision.status_code, 200)
                self.assertEqual(decision.json()["resultat"]["id"], 123)
                self.assertEqual(workflow.invoke.call_count, 2)


    def test_cancel_returns_workflow_result(self):
        agent = types.ModuleType("agent.agent")
        agent.ask_with_citations = lambda *a, **k: ("", [], [], [], [])
        workflow_module = types.ModuleType("workflow_ticket")
        workflow = Mock()
        workflow_module.app = workflow
        draft = {"equipment_id": "P-101", "title": "Bruit", "description": "Bruit anormal"}
        workflow.invoke.side_effect = [
            {"__interrupt__": [SimpleNamespace(value={"brouillon": draft, "tickets_ouverts": []})]},
            {"resultat": "Annule"},
        ]
        workflow.get_state.return_value = SimpleNamespace(next=("approuver",))
        with patch.dict(sys.modules, {"agent.agent": agent, "workflow_ticket": workflow_module}):
            import api
            with patch.object(api, "authenticate", return_value={"user": "tech1", "role": "technicien"}), \
                 patch.object(api, "set_role"):
                client = TestClient(api.app)
                response = client.post("/ticket-drafts", json={"equipment_id": "P-101", "probleme": "Bruit"})
                self.assertEqual(response.status_code, 200)
                decision = client.post(f"/ticket-drafts/{response.json()['draft_id']}/decision",
                                       json={"decision": "non"})
                self.assertEqual(decision.status_code, 200)
                self.assertEqual(decision.json()["resultat"], "Annule")
                self.assertEqual(workflow.invoke.call_count, 2)


if __name__ == "__main__":
    unittest.main()
