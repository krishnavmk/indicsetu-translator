# Public source review — 18 December 2026

A fresh full mirror of `krishnavmk/indicsetu-translator` was reviewed, rather than
relying only on the publishing checkout. This records checks at the time of review,
not a guarantee about all possible secrets or future changes.

## Reviewed surfaces

- All remote branches and tags: one branch (`main`), no tags, and two public commits
  before this documentation update. No original private repository history is present.
- Gitleaks v8.30.1 scanned the full public history and current source with redacted
  output and no secret allowlist: zero findings.
- A separate comparison against available non-example private configuration values
  examined 138 unique public-history blobs: zero matches. Credential values were
  never printed, saved into the audit, or added to the public repository.
- Checked current and historical file paths: no actual `.env` files, private keys,
  auth configuration, database files, logs, dumps, downloaded weights, business plans,
  or internal planning/publication documents were found. Sanitized `.env.example`
  files are intentionally public; their development examples are not live credentials.
- Both hosted `web-dist` artifacts from the public repository were downloaded into
  a temporary directory and scanned: zero detected secrets. CI uses synthetic local
  API configuration and an empty payment-provider key when building these bundles.
- PNG files contained no text, compressed text, international text or EXIF metadata.
  Local-path/private-network pattern matches were package-version syntax in the npm
  lockfile, not machine paths or private server addresses.
- GitHub reported zero open secret-scanning alerts. Secret scanning, push protection,
  and private vulnerability reporting were enabled at review time.

Source code, administrator UI, payment integration logic and upstream third-party
author/attribution information are intentionally public. The operator's passwords,
provider tokens, production records and private business documents are not needed
to build from this repository.

## Documentation corrections

The README now describes self-hosting, model sizes/revisions, local setup, API usage,
optional billing, tests, and verification limits. Removed the hosted-service pricing
pitch and production endpoint table. The API guide now describes direct Indic-to-Indic
translation and the actual registration consent fields. Native setup explains the
host PostgreSQL connection and compiler requirements. Deployment examples use an
operator-controlled domain and correct Compose log/configuration instructions.

## Limits and continued care

Pattern scans can miss unknown credentials and do not prove application security.
This review does not inspect the operator's deployed infrastructure, private account
settings, external container registries, or copies held elsewhere. The trained-model
and API verification results have separate receipts in `docs/quality`; they establish
CPU smoke/equivalence behavior, not complete language quality or production acceptance.

Keep the source/history secret scan in CI. Review any new artifacts and dependencies
before distribution. If a real credential is exposed, revoke it first and address
history, hosted artifacts and other copies as needed. Report vulnerabilities through
[private reporting](https://github.com/krishnavmk/indicsetu-translator/security/advisories/new).
