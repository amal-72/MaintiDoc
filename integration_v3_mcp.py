"""Explicit integration run against the local MCP service and a temporary database."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from langgraph.types import Command


class V3MCPIntegrationTests(unittest.TestCase):
    def test_real_mcp_cancellation_on_temporary_database(self):
        from workflow_ticket import app, call

        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"MAINTIDOC_TICKETS": str(Path(directory) / "tickets.db")}):
                before = call("get_open_tickets", equipment_id="P-101")
                cfg = {"configurable": {"thread_id": str(uuid4())}}
                first = app.invoke({"user": "tech1", "equipment_id": "P-101",
                                    "probleme": "Bruit de demonstration"}, cfg)
                self.assertIn("__interrupt__", first)
                result = app.invoke(Command(resume="non"), cfg)
                after = call("get_open_tickets", equipment_id="P-101")
                self.assertEqual(result["resultat"], "Annule")
                self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
