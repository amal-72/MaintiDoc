import unittest
from rag.citations import cited_passages, context_passages, format_sources, normalize_inline_references


class CitationTests(unittest.TestCase):
    def test_only_cited_context_is_returned(self):
        context = "[doc:a.pdf][p.2] First passage.\n\n[doc:b.pdf][p.4] Second passage."
        result = cited_passages("Claim [doc:b.pdf][p.4].", context)
        self.assertEqual(result, [{"source": "b.pdf", "page": 4, "passage": "Second passage."}])

    def test_unknown_references_are_excluded(self):
        self.assertEqual(cited_passages("[doc:x.pdf][p.1]", "[doc:a.pdf][p.1] Text"), [])

    def test_repeated_references_and_format(self):
        context = "[doc:a.pdf][p.2] Text."
        result = cited_passages("[doc:a.pdf][p.2] [doc:a.pdf][p.2]", context)
        self.assertEqual(len(result), 1)
        self.assertIn("a.pdf p.2", format_sources(result))

    def test_normalize_inline_references(self):
        from rag.schemas import SourceReference
        refs = [SourceReference(source="a.pdf", page=2)]
        text = normalize_inline_references("[doc :a .pdf][p.2] [doc:x.pdf][p.9]", refs)
        self.assertEqual(text.strip(), "a.pdf p.2")

    def test_incomplete_context(self):
        self.assertEqual(context_passages("[doc:a.pdf][p.2]"), {})


if __name__ == "__main__":
    unittest.main()
