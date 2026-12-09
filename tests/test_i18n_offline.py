"""Offline checks against the installed DeepL and BeautifulSoup versions."""
import inspect
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_english_site as en
import prepare_korean_site as ko


class TranslationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = en.TranslationCache(Path(self.temp.name) / "cache.json")

    def test_real_client_construction_and_mocked_translate(self):
        # Construct the installed SDK client with a non-secret dummy key.
        # Patch its transport-facing method BEFORE any translation.
        translator = en.EnglishTranslator("offline-test-key", self.cache)
        self.assertIsInstance(translator.client, en.deepl.DeepLClient)
        inspect.signature(translator.client.translate_text).bind(
            ["안녕하세요"], source_lang="KO", target_lang="EN-US",
            preserve_formatting=True,
        )
        with patch.object(
            translator.client, "translate_text",
            return_value=[SimpleNamespace(text="Hello")],
        ) as mocked:
            self.assertEqual(translator.translate_many(["안녕하세요", "안녕하세요", "English"]),
                             {"안녕하세요": "Hello", "English": "English"})
            mocked.assert_called_once_with(
                ["안녕하세요"], source_lang="KO", target_lang="EN-US",
                preserve_formatting=True,
            )
        self.cache.save()
        cached = en.EnglishTranslator(None, en.TranslationCache(self.cache.path))
        self.assertEqual(cached.translate_one("안녕하세요"), "Hello")
        with self.assertRaisesRegex(RuntimeError, "API key is required"):
            cached.translate_one("번역되지 않은 문장")

    def test_html_markup_and_code_preserved(self):
        translator = en.EnglishTranslator(None, self.cache)
        self.cache.set("안녕하세요", "Hello")
        soup = BeautifulSoup(
            '<html><head></head><body><p class="lead"> 안녕하세요 </p>'
            '<img src="images/photo.jpg" alt="안녕하세요">'
            '<script>const label = "안녕하세요";</script>'
            '<a href="data/grad_handbook.pdf">PDF</a></body></html>',
            "html.parser",
        )
        en.translate_html(soup, translator)
        en.rewrite_paths(soup)
        en.set_language_metadata(soup, "index.html")
        self.assertEqual(soup.html["lang"], "en")
        self.assertEqual(soup.p["class"], ["lead"])
        self.assertEqual(soup.p.get_text(), " Hello ")
        self.assertEqual(soup.img["alt"], "Hello")
        self.assertEqual(soup.img["src"], "../images/photo.jpg")
        self.assertIn("안녕하세요", soup.script.string)
        self.assertEqual(soup.a["href"], "../data/grad_handbook.pdf")

    def test_korean_language_toggle(self):
        path = Path(self.temp.name) / "index.html"
        path.write_text(
            '<html><head></head><body><div id="langSwitcher">Old</div>'
            '<div id="google_translate_element"></div></body></html>',
            encoding="utf-8",
        )
        ko.process(path)
        soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        self.assertEqual(soup.html["lang"], "ko")
        self.assertEqual(soup.select_one("#langSwitcher a")["href"], "en/")
        self.assertIsNone(soup.select_one("#google_translate_element"))
        self.assertIsNotNone(soup.find("link", href="css/language-toggle.css"))


if __name__ == "__main__":
    unittest.main()
