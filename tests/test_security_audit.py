"""Offline checks for audit coverage, failure semantics and version discovery."""
import json
from datetime import date
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_browser_dependencies as audit


class AuditTests(unittest.TestCase):
    def test_current_inventory(self):
        items, manual = audit.inventory(audit.ROOT)
        names = {item["name"] for item in items}
        self.assertTrue({"jquery", "dompurify", "bootstrap", "marked", "@sveltia/cms", "leaflet", "xlsx"} <= names)
        self.assertTrue(manual)

    def test_findings_and_unavailable_service_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "report.json"
            self.assertEqual(audit.audit(audit.ROOT, output, lambda _: []), 0)
            self.assertEqual(audit.audit(audit.ROOT, output, lambda _: ["TEST-ADVISORY"]), 1)
            self.assertTrue(json.loads(output.read_text())["packages"][0]["advisories"])
            def unavailable(_):
                raise TimeoutError("offline")
            self.assertEqual(audit.audit(audit.ROOT, output, unavailable), 1)
            self.assertTrue(json.loads(output.read_text())["errors"])

    def test_sheetjs_exact_source_and_advisories(self):
        items, _ = audit.inventory(audit.ROOT)
        item = next(p for p in items if p["name"] == "xlsx")
        self.assertEqual(item["sources"], [audit.SHEETJS_CDN])
        ids = list(audit.SHEETJS_ADVISORIES)
        current = date(2026, 12, 9)
        active, reviewed = audit.assess_advisories(item, ids + ["NEW-ADVISORY"], current)
        self.assertEqual(active, ["NEW-ADVISORY"])
        self.assertEqual({d["id"] for d in reviewed}, set(ids))
        for changed in (
            {**item, "version": "0.20.1"},
            {**item, "version": "0.20.4"},
            {**item, "sources": ["npm:xlsx"]},
            {**item, "sources": [audit.SHEETJS_CDN, "another-source"]},
            {**item, "name": "other"},
        ):
            self.assertEqual(audit.assess_advisories(changed, ids, current), (sorted(ids), []))
        self.assertEqual(audit.assess_advisories(item, ids, audit.SHEETJS_REVIEW_UNTIL), (sorted(ids), []))

    def test_html_asset_detection(self):
        parser = audit.Assets()
        parser.feed('<link rel="canonical" href="https://example.com/">'
                    '<script src="https://example.com/a.js"></script>'
                    '<link rel="stylesheet" href="https://example.com/a.css">')
        self.assertEqual(parser.urls, ["https://example.com/a.js", "https://example.com/a.css"])


if __name__ == "__main__":
    unittest.main()
