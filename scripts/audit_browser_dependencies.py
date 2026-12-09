#!/usr/bin/env python3
"""Audit direct browser dependency versions against OSV, without credentials."""
import argparse
from datetime import date
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
VERSION = r"(\d+\.\d+\.\d+)"
VENDORS = {
    "js/jquery.min.js": ("jquery", r"jQuery v" + VERSION),
    "js/dompurify.min.js": ("dompurify", r"DOMPurify " + VERSION),
    "js/bootstrap.bundle.min.js": ("bootstrap", r"Bootstrap\s+v" + VERSION),
    "css/bootstrap.min.css": ("bootstrap", r"Bootstrap\s+v" + VERSION),
}
CDN = (
    (r"https://cdn\.jsdelivr\.net/npm/marked@" + VERSION + r"/lib/marked\.umd\.js", "marked"),
    (r"https://unpkg\.com/@sveltia/cms@" + VERSION + r"/dist/sveltia-cms\.js", "@sveltia/cms"),
    (r"https://unpkg\.com/leaflet@" + VERSION + r"/dist/leaflet\.(?:css|js)", "leaflet"),
    (r"https://cdn\.jsdelivr\.net/npm/bootstrap-icons@" + VERSION + r"/font/bootstrap-icons\.min\.css", "bootstrap-icons"),
    (r"https://cdnjs\.cloudflare\.com/ajax/libs/font-awesome/" + VERSION + r"/css/all\.min\.css", "@fortawesome/fontawesome-free"),
    (r"https://cdn\.sheetjs\.com/xlsx-" + VERSION + r"/package/dist/xlsx\.full\.min\.js", "xlsx"),
)
# Narrow, time-limited applicability decisions, not blanket ignored IDs.
# Only the exact official CDN release verified on 2026-12-09 qualifies.
SHEETJS_CDN = "https://cdn.sheetjs.com/xlsx-0.20.3/package/dist/xlsx.full.min.js"
SHEETJS_REVIEW_UNTIL = date(2027, 3, 9)
SHEETJS_ADVISORIES = {
    "GHSA-4r6h-8v6p-xvw6": {
        "cve": "CVE-2023-30533", "fixed_version": "0.19.3",
        "reference": "https://cdn.sheetjs.com/advisories/CVE-2023-30533",
    },
    "GHSA-5pgg-2g8v-p4x9": {
        "cve": "CVE-2024-22363", "fixed_version": "0.20.2",
        "reference": "https://cdn.sheetjs.com/advisories/CVE-2024-22363",
    },
}

EXTERNAL = {
    "https://ssl.daumcdn.net/dmaps/map_js_init/roughmapLoader.js": "Kakao map service (unversioned)",
    "https://embed.ycb.me": "YouCanBookMe service (unversioned)",
}
LIMITATIONS = [
    "Local Bootstrap Icons CSS/font version not established",
    "Sticky Plugin 1.0.3 and modified legacy appear/countTo code: manual source review; package identity not established",
    "Bundled/transitive JS dependencies, including embedded Popper and CMS dependencies, not enumerated",
    "SheetJS 0.20.3 is distributed outside npm; npm advisory matching may be incomplete",
    "External services, browser/OS, and application-specific flaws not covered",
]


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            url = attrs.get("src")
        elif tag == "link" and "stylesheet" in (attrs.get("rel") or "").lower().split():
            url = attrs.get("href")
        else:
            return
        if url and (url.startswith(("https://", "http://", "//"))):
            self.urls.append(url)


def inventory(root):
    items = {}
    review = list(LIMITATIONS)
    sources = {}
    def add(name, version, location, source):
        items.setdefault((name, version), set()).add(location)
        sources.setdefault((name, version), set()).add(source)

    for path, (name, regex) in VENDORS.items():
        match = re.search(regex, (root / path).read_text(encoding="utf-8")[:1000])
        if not match:
            raise ValueError("Cannot identify vendor version: " + path)
        add(name, match.group(1), path, path)
    if len([key for key in items if key[0] == "bootstrap"]) != 1:
        raise ValueError("Bootstrap CSS and JS versions disagree")
    for page in sorted(root.glob("*.html")) + [root / "admin/index.html"]:
        parser = Assets()
        parser.feed(page.read_text(encoding="utf-8"))
        for url in parser.urls:
            for regex, name in CDN:
                match = re.fullmatch(regex, url)
                if match:
                    add(name, match.group(1), page.relative_to(root).as_posix(), url)
                    break
            else:
                if url not in EXTERNAL:
                    raise ValueError("Unreviewed external script/stylesheet in " + page.name)
                message = EXTERNAL[url]
                if message not in review:
                    review.append(message)
    return [
        {"ecosystem": "npm", "name": name, "version": version, "locations": sorted(locations),
         "sources": sorted(sources[(name, version)])}
        for (name, version), locations in sorted(items.items())
    ], review


def osv_query(item):
    """Follow pagination; fail if the advisory service cannot be queried."""
    query = {"package": {"ecosystem": item["ecosystem"], "name": item["name"]}, "version": item["version"]}
    found = set()
    seen = set()
    while True:
        request = Request("https://api.osv.dev/v1/query", data=json.dumps(query).encode(),
                          headers={"Content-Type": "application/json", "User-Agent": "yonsei-comm-security-audit"})
        with urlopen(request, timeout=60) as response:
            result = json.load(response)
        if not isinstance(result, dict) or "error" in result or "code" in result:
            raise ValueError("Invalid OSV response")
        vulns = result.get("vulns", [])
        if not isinstance(vulns, list):
            raise ValueError("Invalid OSV vulnerability list")
        for vuln in vulns:
            if not vuln.get("withdrawn"):
                found.add(vuln["id"])
        token = result.get("next_page_token")
        if not token:
            return sorted(found)
        if token in seen:
            raise ValueError("Repeated OSV page token")
        seen.add(token)
        query["page_token"] = token


def assess_advisories(item, ids, today=None):
    """Retain raw matches; only reviewed, exact-source findings are not applicable."""
    today = today or date.today()
    eligible = (
        item["ecosystem"] == "npm" and item["name"] == "xlsx"
        and item["version"] == "0.20.3"
        and item.get("sources") == [SHEETJS_CDN]
        and today < SHEETJS_REVIEW_UNTIL
    )
    active, reviewed = [], []
    for advisory in sorted(set(ids)):
        if eligible and advisory in SHEETJS_ADVISORIES:
            reviewed.append({
                "id": advisory, **SHEETJS_ADVISORIES[advisory],
                "reason": "Official CDN release is beyond the upstream affected range; npm advisory mismatch",
                "reviewed_on": "2026-12-09",
                "review_until_exclusive": SHEETJS_REVIEW_UNTIL.isoformat(),
                "tracking": "https://github.com/google/osv-scanner/issues/3073",
            })
        else:
            active.append(advisory)
    return active, reviewed


def audit(root, output, query=osv_query):
    items, review = inventory(root)
    report = {"packages": [], "manual_review": review, "errors": []}
    for item in items:
        try:
            ids = query(item)
            active, reviewed = assess_advisories(item, ids)
            status = "findings" if active else ("reviewed_not_affected" if reviewed else "no_known_findings")
            report["packages"].append({
                **item, "raw_advisories": ids, "advisories": active,
                "reviewed_not_affected": reviewed, "status": status,
            })
        except Exception as exc:
            report["packages"].append({**item, "advisories": [], "status": "scan_error"})
            report["errors"].append({"name": item["name"], "version": item["version"], "error_type": type(exc).__name__})
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Browser package audit (direct dependencies only):")
    for item in report["packages"]:
        print(f"{item['name']} {item['version']}: {item['status']} {' '.join(item['advisories'])}")
        for decision in item.get("reviewed_not_affected", []):
            print(f"  Not affected: {decision['id']} fixed in {decision['fixed_version']}; "
                  f"{decision['reference']}; review before {decision['review_until_exclusive']}")
    for item in review:
        print("Manual review:", item)
    return int(bool(report["errors"] or any(p["advisories"] for p in report["packages"])))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        return audit(ROOT, args.output)
    except Exception as exc:
        # A discovery failure must not look like a clean audit.
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({"status": "scan_error", "error_type": type(exc).__name__}) + "\n")
        print("Browser dependency inventory failed:", str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
