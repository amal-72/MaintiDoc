import os
import unittest
from unittest.mock import Mock, patch

from ingestion.extract import ocr


class OCRTests(unittest.TestCase):
    def test_configured_language_is_used(self):
        page = Mock()
        page.get_text.return_value = "recognized text"
        with patch.dict(os.environ, {"MAINTIDOC_OCR_LANG": "eng"}):
            self.assertEqual(ocr(page), "recognized text")
        page.get_textpage_ocr.assert_called_once_with(language="eng", dpi=300, full=True)

    def test_missing_ocr_returns_empty_text(self):
        page = Mock()
        page.number = 0
        page.get_textpage_ocr.side_effect = RuntimeError("missing OCR")
        with self.assertLogs("ingestion.extract", level="WARNING"):
            self.assertEqual(ocr(page), "")


if __name__ == "__main__":
    unittest.main()
