"""Local end-to-end workflow test with a disposable ticket database."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4


class MaintenanceIntegrationTests(unittest.TestCase):
    def test_prepare_approve_and_cancel(self):
        from langgraph.types import Command
        from workflow_ticket import app, call

        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"MAINTIDOC_TICKETS": str(Path(directory) / "tickets.db")}):
                for decision in ("oui", "non"):
                    cfg = {"configurable": {"thread_id": str(uuid4())}}
                    result = app.invoke({"user": "tech1", "equipment_id": "P-101",
                                         "probleme": "Bruit de demonstration"}, cfg)
                    self.assertIn("__interrupt__", result)
                    app.invoke(Command(resume=decision), cfg)
                tickets = call("get_open_tickets", equipment_id="P-101")
                self.assertEqual(len(tickets), 1)
                self.assertEqual(tickets[0]["title"], "Bruit de demonstration")


if __name__ == "__main__":
    unittest.main()
