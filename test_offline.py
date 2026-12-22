"""Exercise optional enrichment without sending requests or loading model files."""
import os
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


class OfflineTest(unittest.TestCase):
    def test_without_key(self):
        google = MagicMock()
        modules = {"google": google, "google.generativeai": google.generativeai,
                   "rapidfuzz": MagicMock()}
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}), patch.dict(sys.modules, modules):
            api = runpy.run_path(str(Path(__file__).parent / "utils/gemini_lookup.py"))
            self.assertIn("error", api["fetch_from_gemini"]("Example"))
            google.generativeai.configure.assert_not_called()
            google.generativeai.GenerativeModel.assert_not_called()
