import unittest

from auto_v2_extractif import extract_page
from rank_v2_auto import assess, distractors
import random


class AutomaticV2Tests(unittest.TestCase):
    def test_explicit_statement_is_traceable(self):
        rows = list(extract_page(
            "The minimum flow rate must be at least 10 percent of the maximum flow rate.",
            "manual.pdf", 4))
        self.assertTrue(rows)
        self.assertEqual(rows[0]["page"], 4)
        self.assertIn("minimum flow rate", rows[0]["question"])
        self.assertEqual(rows[0]["passage"], rows[0]["evidence"])

    def test_margin_and_provenance(self):
        row = {"id": "a"}
        negatives = [{"id": "b"}]
        result = assess(row, negatives, [4.0, 2.0], 0.25)
        self.assertTrue(result["auto_accepted"])
        self.assertFalse(result["human_verified"])
        self.assertFalse(assess(row, negatives, [2.0, 4.0], 0.25)["auto_accepted"])

    def test_distractors_exclude_target_page(self):
        rows = [{"id": str(i), "source": "a.pdf", "page": i} for i in range(8)]
        result = distractors(rows[0], rows, random.Random(42))
        self.assertEqual(len(result), 3)
        self.assertNotIn(rows[0], result)


if __name__ == "__main__":
    unittest.main()
