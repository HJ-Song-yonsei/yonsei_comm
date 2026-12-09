"""Regression checks for the public artifact allowlist (no network/API key)."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "public_site", Path(__file__).resolve().parents[1] / "scripts" / "prune_public_site.py"
)
site = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(site)


class PublicArtifactTests(unittest.TestCase):
    def test_prune_preserves_public_files_and_removes_development_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "build"
            root.mkdir()
            public = [
                ".nojekyll", "CNAME", "index.html", "admin/index.html", "admin/config.yml",
                "en/index.html", "en/data/network_map.json", "data/posts.json",
                "data/files/한글 공고.pdf", "data/posts/notice.html",
                "data/posts/notice.fld/filelist.xml", "data/jobpost/noname.md",
                "data/course_info_graduate.xlsx", "css/style.css", "js/board.js",
                "fonts/Metropolis/font.woff2", "images/facilities/photo.jpg",
            ]
            internal = [
                ".DS_Store", ".env", ".github/workflows/pages.yml", "config/private.yml",
                "scripts/build.py", "i18n/DEEPL_SETUP.md", "requirements-i18n.txt",
                "package.json", "admin/SECURITY.md", "data/.DS_Store",
                "data/fis_publications_all.json", "data/fis_publications_review.json",
                "data/fis_domestic_publications.json", "data/new_private.json",
                "data/files/.env", "data/posts/dev.py", "images/private.yml",
                "en/notes.md", "en/data/private.json", "new_unreviewed.html",
            ]
            for name in public + internal:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name, encoding="utf-8")
            outside = Path(directory) / "outside.txt"
            outside.write_text("must survive", encoding="utf-8")
            (root / "data/files/link.pdf").symlink_to(outside)
            site.prune(root)
            self.assertTrue(all((root / name).is_file() for name in public))
            self.assertTrue(all(not (root / name).exists() for name in internal))
            self.assertFalse((root / "data/files/link.pdf").is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), "must survive")

    def test_verify_rejects_unexpected_and_missing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "build"
            root.mkdir()
            (root / "secret.txt").write_text("test", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "Unexpected"):
                site.verify(root)
            (root / "secret.txt").unlink()
            with self.assertRaisesRegex(RuntimeError, "Missing required"):
                site.verify(root)

    def test_rejects_non_build_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(RuntimeError, "generated build"):
                site.prune(Path(directory))


if __name__ == "__main__":
    unittest.main()
