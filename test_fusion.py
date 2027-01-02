import unittest
from retrieval.fusion import fuse_figures


class FusionTests(unittest.TestCase):
    def test_shared_figure_is_promoted(self):
        a = {"source": "a.pdf", "page": 1, "path": "a", "caption": "A"}
        b = {"source": "b.pdf", "page": 2, "path": "b", "caption": "B"}
        result = fuse_figures([a, b], [b], k=2)
        self.assertEqual(result[0]["path"], "b")
        self.assertGreater(result[0]["score"], result[1]["score"])

    def test_duplicate_in_one_ranking_counts_once(self):
        a = {"source": "a.pdf", "page": 1, "path": "a"}
        self.assertEqual(fuse_figures([a, a])[0]["score"], 1 / 61)

    def test_invalid_cutoff(self):
        with self.assertRaises(ValueError):
            fuse_figures([], k=0)


if __name__ == "__main__":
    unittest.main()
