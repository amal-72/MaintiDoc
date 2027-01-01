import tempfile
import unittest
from pathlib import Path

import pymupdf

from audit_v2 import audit
from select_v2_auto import select


class FinalV2Tests(unittest.TestCase):
    def test_selection_deduplicates_normalized_text(self):
        rows = [
            {"question": "What is the flow?", "passage": "Flow is 10.", "auto_accepted": True},
            {"question": "What is the flow!", "passage": "Another passage.", "auto_accepted": True},
            {"question": "What is the pressure?", "passage": "Pressure is 5.", "auto_accepted": True},
        ]
        self.assertEqual(len(select(rows, 2)), 2)

    def test_audit_checks_pdf_page(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with pymupdf.open() as doc:
                page = doc.new_page()
                page.insert_text((40, 80), "The minimum flow rate is 10 percent.")
                doc.save(root / "manual.pdf")
            rows = [{"id": "a", "source": "manual.pdf", "page": 1, "split": "train",
                     "question": "What is the minimum flow rate?",
                     "passage": "The minimum flow rate is 10 percent."}]
            result = audit(rows, root)
            self.assertEqual(result["source_page_match_failures"], [])
            rows[0]["page"] = 2
            self.assertEqual(audit(rows, root)["source_page_match_failures"], ["a"])


if __name__ == "__main__":
    unittest.main()
