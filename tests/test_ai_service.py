import unittest
from unittest.mock import patch

from services import ai_service


class AIFallbackTests(unittest.TestCase):
    def test_generate_summary_falls_back_when_gemini_fails(self):
        class FakeModel:
            def generate_content(self, prompt):
                raise RuntimeError("API key not valid. Please pass a valid API key.")

        with patch("services.ai_service._get_model", return_value=FakeModel()):
            summary = ai_service.generate_summary("Photosynthesis converts light into energy.", "english")

        self.assertIsInstance(summary, str)
        self.assertTrue(summary.strip())
        self.assertIn("Photosynthesis", summary)

    def test_generate_highlights_falls_back_with_mark_tags(self):
        class FakeModel:
            def generate_content(self, prompt):
                raise RuntimeError("API key not valid. Please pass a valid API key.")

        with patch("services.ai_service._get_model", return_value=FakeModel()):
            highlights = ai_service.generate_highlights("Photosynthesis turns light into energy in plants.", "english")

        self.assertIsInstance(highlights, str)
        self.assertIn("<mark>", highlights)
        self.assertIn("Photosynthesis", highlights)


if __name__ == "__main__":
    unittest.main()
