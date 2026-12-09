#!/usr/bin/env python3
"""Secret-free browser fixture: vendor compatibility, sticky/counter, Markdown XSS."""
from pathlib import Path
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MARKED = "https://cdn.jsdelivr.net/npm/marked@18.4.1/lib/marked.umd.js"


def verify_references():
    pages = sorted(ROOT.glob("*.html"))
    assert len(pages) >= 20
    for path in pages:
        soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        refs = [tag["src"] for tag in soup.find_all("script", src=True)]
        assert "js/click-scroll.js" not in refs, path
        if path.name in {"notice.html", "jobnotice.html"}:
            assert [ref for ref in refs if "marked" in ref] == [MARKED], path
            assert "js/dompurify.min.js" in refs, path
            assert "js/content-security.js" in refs, path
        else:
            assert refs.count("js/jquery.min.js") == 1, path


def main():
    verify_references()
    # Fetch the exact public browser bundle without any authentication.
    with urlopen(Request(MARKED, headers={"User-Agent": "yonsei-comm-ci"}), timeout=60) as response:
        marked = response.read().decode("utf-8")
    assert len(marked) > 10000 and not marked.lstrip().lower().startswith("<html")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_content("""
          <!doctype html>
          <html><head><meta charset="utf-8"></head><body style="margin:0">
          <div style="height:50px"></div><nav class="navbar" style="height:40px">Menu</nav>
          <div class="counter-thumb"><span class="counter-number" data-from="1"
          data-to="1972" data-speed="100" data-refresh-interval="20"></span></div>
          <div style="height:2000px"></div></body></html>
        """)
        for name in ("jquery.min.js", "bootstrap.bundle.min.js", "jquery.sticky.js",
                     "counter.js", "custom.js", "dompurify.min.js", "content-security.js"):
            page.add_script_tag(path=str(ROOT / "js" / name))
        page.add_script_tag(content=marked)
        assert page.evaluate("jQuery.fn.jquery") == "3.8.0"
        assert page.evaluate("typeof bootstrap.Dropdown") == "function"
        assert page.evaluate("typeof jQuery.fn.sticky") == "function"
        page.wait_for_function("document.querySelector('.counter-number').textContent === '1972'")
        page.wait_for_selector(".sticky-wrapper")
        assert page.evaluate("document.compatMode") == "CSS1Compat"
        assert page.evaluate("jQuery(window).height() === innerHeight")
        assert page.evaluate("document.documentElement.scrollHeight > innerHeight + 300")
        try:
            page.evaluate("window.scrollTo(0, 300)")
            page.wait_for_function("window.scrollY >= 299")
            page.wait_for_function("getComputedStyle(document.querySelector('.navbar')).position === 'fixed'")
            page.wait_for_function("Math.abs(document.querySelector('.navbar').getBoundingClientRect().top) <= 1")
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_function("window.scrollY === 0")
            page.wait_for_function("getComputedStyle(document.querySelector('.navbar')).position !== 'fixed'")
        except Exception:
            print("Sticky diagnostics:", page.evaluate("""() => ({
                mode: document.compatMode, scrollY, innerHeight,
                jqueryWindowHeight: jQuery(window).height(),
                documentHeight: jQuery(document).height(),
                wrapperTop: jQuery('.sticky-wrapper').offset().top,
                navbarPosition: getComputedStyle(document.querySelector('.navbar')).position
            })"""), "Page errors:", errors, flush=True)
            raise
        assert page.evaluate("""() => {
          const target = document.createElement('div');
          target.innerHTML = ContentSecurity.sanitizeHTML(marked.parse(
            '# 공지사항\\n\\n**Important**\\n\\n[Link](https://example.com)\\n\\n' +
            '<img src=x onerror="window.__xss=1"><script>window.__xss=1</script>' +
            '<a href="javascript:alert(1)">bad</a>'
          ));
          return target.querySelector('h1').textContent === '공지사항' &&
            target.querySelector('strong').textContent === 'Important' &&
            target.querySelector('a[href="https://example.com"]') !== null &&
            !target.querySelector('script, [onerror], a[href^="javascript:"]') &&
            !window.__xss;
        }"""), "Markdown rendering/sanitization regression"
        assert not errors, errors
        browser.close()
    print("Browser fixture passed: jQuery, Bootstrap, sticky, counter, Marked and sanitization")


if __name__ == "__main__":
    main()
