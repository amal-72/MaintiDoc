import unittest
from unittest.mock import patch
from uuid import uuid4


class DraftWorkflowTests(unittest.TestCase):
    def test_draft_contains_equipment_history(self):
        from workflow_ticket import rediger
        draft = rediger({"equipment_id": "P-101", "probleme": "Bruit anormal",
                         "historique": ["Remplacement de garniture"]})["brouillon"]
        self.assertEqual(draft["equipment_id"], "P-101")
        self.assertEqual(draft["title"], "Bruit anormal")
        self.assertIn("Remplacement de garniture", draft["description"])

    def test_workflow_prepares_draft(self):
        from workflow_ticket import app

        def consult(tool, **kwargs):
            if tool == "get_equipment_history":
                return ["Remplacement de garniture"]
            if tool == "get_open_tickets":
                return []
            raise AssertionError("Unexpected tool")

        with patch("workflow_ticket.call", side_effect=consult) as calls:
            result = app.invoke(
                {"user": "test", "equipment_id": "P-101", "probleme": "Bruit anormal"},
                {"configurable": {"thread_id": str(uuid4())}})
        self.assertEqual(result["__interrupt__"][0].value["brouillon"]["title"], "Bruit anormal")
        self.assertEqual([c.args[0] for c in calls.call_args_list],
                         ["get_equipment_history", "get_open_tickets"])


if __name__ == "__main__":
    unittest.main()
