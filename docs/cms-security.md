# CMS and deployment security

## CMS
- The script and schema are pinned to Sveltia CMS 5.6.8, matching the official release. The Pages CI checks that both pinned CDN paths are retrievable and use the same version.
- Exact pinning prevents unreviewed version changes but also stops automatic security upgrades. Review upstream releases at least monthly and promptly after advisories; update both pins together. Dependabot does not manage these CDN URLs or vendored browser libraries.
- The CMS still uses GitHub PAT authentication and the public /admin/ URL. This PR does not implement IP restrictions, GitHub App authentication, CSP, editorial approvals, or MFA enforcement. The referrer policy is defense in depth, not access control.
- Use individual accounts with MFA and the least privilege supported by the GitHub repository and CMS. Prefer an expiring fine-grained token scoped to this repository, Contents read/write and Metadata read, where supported. Outside collaborators may have fine-grained token restrictions. Do not share tokens, use shared browser profiles, or commit credentials. Revoke unused or exposed tokens.
- Test login, listing, editing, saving and attachment handling with an authorized account. Test a harmless edit and revert it as appropriate. Never use a real token in CI.

## Actions and dependency updates
- First-party Actions are pinned to verified release commit SHAs. Pages build uses contents: read and disables persisted checkout credentials. Pages deploy alone receives pages: write and id-token: write.
- Pure and FIS retain contents: write and checkout credentials for their existing direct pushes; their dependency names are now declared in requirements-pure.txt and requirements-fis.txt, without changing the installed package names. No triggers or data generation code changed.
- PR #9 public artifact allowlist and its regression checks remain in force. The upload action is configured to retain .nojekyll; no other hidden files are allowed.
- Dependabot version updates are configured weekly for GitHub Actions and pip. Verify the repository security settings for alerts, security updates, secret scanning, and push protection separately. The config does not establish an automatic vulnerability audit, nor does it update vendored assets.
- The Pages workflow runs a secret-free dependency job for every PR and push: install all requirements, pip check, compile scripts, offline SDK/HTML tests and the public artifact tests. Dependabot and fork PRs skip the separate DeepL build, cache and deployment. For an approved dependency update, copy the reviewed change into a trusted maintainer branch and require the full bilingual build before merging. Never use pull_request_target to expose secrets to PR code.
- Before merging, verify Pages PR build and CMS CDN check. After merging, verify Pages deployment, CMS login and browser behavior, and observe the next Pure/FIS scheduled runs. Check that internal URLs excluded by PR #9 still return 404.
