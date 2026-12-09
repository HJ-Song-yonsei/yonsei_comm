# Frontend dependency maintenance

- jQuery 3.8.0: official unmodified distribution, compared across the jquery and jquery-dist release tags. The 3.x line receives critical fixes only. Keep the existing sticky/counter plugins for now; migration to 4.x or native replacements requires real-site visual and behavior checks.
- Marked 18.4.1: exact version and official browser UMD path on jsDelivr, used by notice and jobnotice. The CDN remains an external dependency; no SRI is claimed. Always retain DOMPurify after Markdown parsing.
- Remove the stale js/click-scroll.js includes: the file does not exist. The unused click-scroll.safe.js is not enabled because its anchor behavior could interfere with Bootstrap dropdowns. No new scrolling behavior is introduced.
- The secret-free CI uses a pinned Playwright release to exercise a browser fixture (sticky navbar, animated counter, Bootstrap availability, Markdown parsing and XSS filtering) and checks the HTML references. It does not compare production screenshots or cover every page interaction.
- Review vendored libraries and CDN pins separately from Dependabot. After merge check homepage, mobile navigation, sticky header, counter, and actual Markdown/HTML/attachment posts. Do not disable sanitization to resolve rendering issues.
