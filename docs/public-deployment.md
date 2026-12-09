# Public Pages deployment boundary (C7)

Only generated public content is deployed. The Pages workflow and local
bilingual build run `scripts/prune_public_site.py` immediately before the final
bilingual verification. The allowlist is fail-closed for unexpected paths and
the verification checks required public pages and feeds.

- Retained: Korean and generated English pages, browser assets, public data and
  attachments, `CNAME`, `.nojekyll`, `robots.txt`, `LICENSE`.
- Retained for the current CMS: `admin/index.html` and `admin/config.yml`.
  These must never contain credentials. This change does not restrict access
  to the CMS URL or change its authentication.
- Excluded: build scripts, internal configuration, translation setup/glossary,
  dependency manifests, hidden files (except root `.nojekyll`), and intermediate
  FIS all/domestic/review exports. The original files remain available in the
  repository for the research-data pipelines.

When adding a new public page, root data feed, or attachment type, review the
allowlist and regression tests in the same PR. Keep confidential material out
of public content directories and out of the public GitHub repository itself.
Excluding a file from Pages does not remove its GitHub copies or history.
The allowlist is path/type based; it is not a content or secret scanner.

After deployment, confirm the homepage, /en/, public PDFs and curriculum
spreadsheets, research data feeds, and CMS login still work. Confirm that
/scripts/, /config/, /i18n/ and the intermediate FIS JSON URLs are no longer
served by Pages. A previously cached copy may require separate handling.
