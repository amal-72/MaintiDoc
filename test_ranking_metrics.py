import unittest

from retrieval.ranking_metrics import page_keys, ranking_scores, unique_pages


class RankingMetricsTests(unittest.TestCase):
    def test_duplicate_chunks_count_once_per_document_page(self):
        rows = [{"source": "a.pdf", "page": 1}, {"source": "a.pdf", "page": 1},
                {"source": "b.pdf", "page": 1}]
        self.assertEqual(len(unique_pages(rows)), 2)
        self.assertEqual(page_keys(rows), [("a.pdf", "1"), ("b.pdf", "1")])

    def test_first_result(self):
        self.assertEqual(ranking_scores(["a", "b"], {"a"}), (1.0, 1.0))

    def test_rank_and_cutoffs(self):
        ndcg, mrr = ranking_scores(["a", "b", "c"], {"b"}, ndcg_k=1, mrr_k=2)
        self.assertEqual(ndcg, 0.0)
        self.assertEqual(mrr, 0.5)

    def test_multiple_relevant_and_duplicates(self):
        self.assertEqual(ranking_scores(["a", "a", "b"], {"a", "b"}), (1.0, 1.0))

    def test_missing_and_invalid(self):
        self.assertEqual(ranking_scores([], {"a"}), (0.0, 0.0))
        with self.assertRaises(ValueError):
            ranking_scores([], set())
        with self.assertRaises(ValueError):
            ranking_scores([], {"a"}, ndcg_k=0)


if __name__ == "__main__":
    unittest.main()
