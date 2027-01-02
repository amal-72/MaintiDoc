import json
import tempfile
import unittest
from pathlib import Path

from build_v2_pilot import examples
from review_v2 import read_rows
from train_v2_pilot import make_candidates, tokens
import random
import pymupdf


class V2PilotTests(unittest.TestCase):
    def test_numeric_cloze_keeps_pdf_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manual.pdf"
            with pymupdf.open() as doc:
                page = doc.new_page()
                page.insert_text((40, 80), "The oven temperature must be 90 C during the first drying phase.")
                page.insert_text((40, 110), "The bearing temperature must remain below 90 degrees during normal operation.")
                page.insert_text((40, 140), "The motor must be operated at 30 rpm during the inspection.")
                doc.save(path)
            rows = list(examples(path))
            self.assertTrue(rows)
            self.assertEqual(rows[0]["answer"], "30 rpm")
            self.assertIn(rows[0]["answer"], rows[0]["passage"])
            self.assertIn("[VALUE]", rows[0]["question"])
            self.assertEqual(rows[0]["review_status"], "pending")

    def test_candidate_pool_has_one_target(self):
        rows = [{"id": str(i), "source": f"{i % 2}.pdf", "page": i + 1} for i in range(20)]
        pool = make_candidates(rows[0], rows, random.Random(42), 4)
        self.assertEqual(len(pool), 4)
        self.assertEqual(sum(x["id"] == rows[0]["id"] for x in pool), 1)

    def test_review_reader(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "review.jsonl"
            path.write_text(json.dumps({"id": "a", "ok": True}) + "\n", encoding="utf-8")
            self.assertTrue(read_rows(path)[0]["ok"])


if __name__ == "__main__":
    unittest.main()
