# Dependency security audit (C6, C19)

The independent Dependency security audit workflow runs on pull requests to main,
pushes to main, Mondays 09:30 KST, and manual dispatch. It uses read-only access,
no DeepL credentials, no production translation cache and no deploy permissions.
It does not change the existing Pages pipeline.

- Python: pip-audit 2.10.1 resolves each requirements-*.txt separately and checks
  direct/transitive dependencies using PyPI advisories. This is a fresh resolution,
  not proof of what an earlier build installed. No automatic remediation or ignored
  advisory list. Failures and known findings fail the audit; review Actions summaries
  and JSON artifacts (requested retention 90 days, subject to repo policy).
- Browser: extract versions from vendored Bootstrap CSS/JS, jQuery and DOMPurify
  headers, and exact CDN references for Marked, CMS, Leaflet, Bootstrap Icons,
  Font Awesome and SheetJS. Query OSV's npm advisory database without installing npm
  dependencies. New unrecognized external script/stylesheet URLs fail inventory.
  No findings means no matching known advisory, not a guarantee of safety.
  Local Bootstrap Icons, embedded/transitive JS, legacy plugins, external services
  and SheetJS advisory coverage limitations require manual review. This is not SCA
  for every nested dependency or a full penetration test.
- Dependabot remains responsible for update PRs for supported manifests; it does
  not automatically update vendored JS or CDN references.

## Repository settings (administrator)

Confirm under Settings > Security / Advanced Security: Dependency graph,
Dependabot alerts and security updates, Secret scanning, and Push protection.
These are separate GitHub settings, not enabled by this YAML. Review existing
alerts under Security; never paste token values into issues, CI logs or PRs.
If a credential was exposed, revoke/rotate it; deleting the current file is
not sufficient. Consider GitHub CodeQL separately for application-code findings.
No credential scan or historical secret scan is claimed by this workflow.
See https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-security-and-analysis-settings-for-your-repository

## Response

Review each failed audit: distinguish a known advisory from resolver/network
failure. Fix through a tested PR; do not silence findings to make CI green.
Record owner, remediation deadline and verification in the security checklist.
Enable notifications for Actions failures in account settings. No issue is
created automatically; reports contain package metadata only. These are short-term
audit reports, not one-year access logs. Archive externally under the university
retention policy if required. Never deploy audit reports; PR #9's allowlist excludes
them and the new tooling.
