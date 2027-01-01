import unittest
from train_reranker import make_pairs, split_for


class TrainingPreparationTests(unittest.TestCase):
    def test_document_split_is_stable(self):
        self.assertEqual(split_for("manual.pdf"), split_for("manual.pdf"))

    def test_pairs_are_balanced(self):
        rows = [{"source": f"{i}.pdf", "question": f"q{i}", "passage": f"p{i}"} for i in range(100)]
        pairs = make_pairs(rows)
        self.assertTrue(all(pairs.values()))
        for part in pairs.values():
            self.assertEqual(sum(p["label"] for p in part), len(part) / 2)

    def test_single_document_has_no_negatives(self):
        pairs = make_pairs([{"source": "a.pdf", "question": "q", "passage": "p"}])
        self.assertFalse(any(pairs.values()))


if __name__ == "__main__":
    unittest.main()
