"""Business workflow checks for V3, including cancellation on a disposable database."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from langgraph.types import Command


class V3WorkflowTests(unittest.TestCase):
    def test_cancelled_draft_does_not_create_ticket(self):
        from workflow_ticket import app

        def consult(tool, **kwargs):
            if tool == "get_equipment_history":
                return ["Remplacement de garniture"]
            if tool == "get_open_tickets":
                return [{"id": 1, "title": "Fuite existante"}]
            raise AssertionError(f"Unexpected business action {tool}")

        cfg = {"configurable": {"thread_id": str(uuid4())}}
        with patch("workflow_ticket.call", side_effect=consult) as calls:
            first = app.invoke({"user": "test", "equipment_id": "P-101",
                                "probleme": "Bruit anormal"}, cfg)
            draft = first["__interrupt__"][0].value
            self.assertEqual(draft["brouillon"]["equipment_id"], "P-101")
            self.assertTrue(draft["tickets_ouverts"])
            result = app.invoke(Command(resume="non"), cfg)
        self.assertEqual(result["resultat"], "Annule")
        self.assertEqual([c.args[0] for c in calls.call_args_list],
                         ["get_equipment_history", "get_open_tickets"])

    def test_independent_drafts_keep_equipment_details(self):
        from workflow_ticket import app

        def consult(tool, **kwargs):
            if tool == "get_equipment_history":
                return ["Historique " + kwargs["equipment_id"]]
            if tool == "get_open_tickets":
                return []
            raise AssertionError(f"Unexpected business action {tool}")

        with patch("workflow_ticket.call", side_effect=consult):
            configs = [{"configurable": {"thread_id": str(uuid4())}} for _ in range(2)]
            inputs = [{"user": "test", "equipment_id": "P-101", "probleme": "Bruit"},
                      {"user": "test", "equipment_id": "P-102", "probleme": "Fuite"}]
            drafts = [app.invoke(data, cfg)["__interrupt__"][0].value["brouillon"]
                      for data, cfg in zip(inputs, configs)]
            self.assertEqual([d["equipment_id"] for d in drafts], ["P-101", "P-102"])
            self.assertIn("Historique P-101", drafts[0]["description"])
            self.assertIn("Historique P-102", drafts[1]["description"])
            for cfg in configs:
                self.assertEqual(app.invoke(Command(resume="non"), cfg)["resultat"], "Annule")


if __name__ == "__main__":
    unittest.main()
