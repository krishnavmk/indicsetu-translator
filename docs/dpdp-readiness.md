# IndicSetu DPDP readiness — 16 October 2026

Local application controls implemented and tested. This is not certification or production acceptance.

IndicSetu is planned as a personally operated Krishiora product at a subdomain of krishiora.com. No DNS, hosting, mailbox or production settings were changed. The operator approved adult-only eligibility; exact public identity and a monitored privacy email are still required. No invented company registration, DPO appointment or mailbox is claimed.

## Legal sources and decisions

[Act 2023](https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf), [final Rules 2025](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf), [notifications and corrigendum](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa).

Rules have phased commencement. Rule 1 places most substantive rules eighteen months after publication. The Act's notice, consent, fiduciary, children and rights provisions are sections 5, 6, 8, 9 and 11–14 respectively. The skill's older quick-reference numbering must not be used for legal conclusions. Counsel/operator review of commencement, corrigendum, applicable retention duties and lawful bases remains a public-launch gate.

Final Rules 6(1)(e) and 8(3) include one-year retention provisions; they must be considered alongside erasure. The implementation conservatively supports metadata/security periods of at least 365 days. That is a technical floor, not a conclusion that every category may be deleted after 365 days. Financial/legal retention may be longer. No translation-text archive was added on the basis of these provisions: that interpretation also requires review. The request response target of 30 days is an internal service target, not a statutory claim.

## Implemented controls

- Versioned unchecked signup acknowledgment, database record of method/time/version, API rejection of missing or stale acknowledgment. Existing accounts must acknowledge the current notice before further authenticated translation. New and existing accounts must declare adult eligibility by default (`PRIVACY_ADULT_ONLY=true`). This is self-declaration, not verified age assurance or parental consent.
- English and Hindi privacy notices. Other Eighth Schedule languages remain a notice-accessibility gap; Hindi text requires human legal/language review.
- Authenticated privacy request workflow for access, correction, erasure, grievance, nomination and withdrawal; scoped user lists, admin review/responses, audit events. A nomination request does not establish or verify an operative nominee.
- One-action withdrawal endpoint and UI button; new authenticated text/document processing blocked while rights endpoints stay accessible. Acknowledgment never reverses withdrawal. In-flight work can finish. Development-only shared mobile-secret bypass has no account identity; production disables it.
- Account export with explicit safe projections, no password hashes/API keys/reset tokens, and no other members' account records. Includes personal wallet/payment/usage records and explains its scope. Processor-held records and an exact recipient inventory need external evidence.
- Profile-name correction with audit event; email and other corrections can be requested for operator review.
- Account closure immediately disables login, existing JWT access, and account API keys. Uses a retained closed user row so wallet/payment foreign keys cannot break closure. Owned organisations must be transferred first; active recurring external subscriptions must be cancelled first. No other members' records are silently destroyed.
- Deferred erasure jobs: eligibility date, reviewer, recorded retention basis, legal hold, processor and backup confirmation. Admin review rejects eligibility less than a year after closure. Execution rejects unresolved holds/confirmations, open accounts, owned organisations and unresolved document storage objects. Eligible personal application records are purged; the profile becomes a closed tombstone. Restricted financial/security identifiers remain under separate review and are not described as anonymous or completely erased.
- Hourly retention maintenance uses an advisory lock, runs off the async event loop, and remains dormant until an admin records an approved policy. Purges expired history, usage, resolved requests, privacy access events and legacy translation logs; respects recorded account legal holds. Financial records, active accounts and open requests are not silently purged by this policy. Organisation-wide and external holds must be mapped by operators before approval.
- Incident preparation endpoints record discovery time, draft user-facing facts, a 72-hour detailed-report target and notification evidence. Closing requires evidence fields for initial/detailed Board reports and affected-user notifications. **No email/Board notification is sent by this feature.** Evidence fields record operator attestations, not independently proven delivery.
- JWT authentication checks current database role and account existence/closure. Authenticated responses use `Cache-Control: no-store`; `nosniff` and no-referrer headers added. CORS does not permit credentialed wildcard requests. New referral bonus descriptions no longer disclose referred users' email. Password reset tokens no longer print in development logs. Schema failure prevents startup rather than serving without controls.
- Production startup requires an operator name, syntactically valid privacy contact and explicit HTTPS origins; child accounts remain disabled. These configuration checks do not prove mailbox delivery or verified operator identity.
- Removed unsupported full-compliance, immediate-memory-destruction, zero-retention and complete-erasure claims from privacy, landing and history pages.

## Operational API

Admin routes require the live database admin role. Use the API's authenticated OpenAPI interface or a trusted internal client; do not paste tokens into shared scripts.

| Action | Endpoint |
|---|---|
| Published notice/contact configuration | GET /v1/privacy/notice |
| Current notice/withdrawal state | GET /v1/privacy/state |
| Explicit notice acknowledgment | POST /v1/privacy/acknowledge |
| One-action withdrawal | POST /v1/privacy/withdraw |
| Download application data | GET /v1/privacy/export |
| Correct name | PATCH /v1/privacy/profile |
| Close account | DELETE /v1/privacy/account (legacy DELETE /v1/auth/me uses same lifecycle) |
| Rights requests | GET/POST /v1/privacy/requests |
| Admin requests/replies | GET /v1/admin/privacy/requests; PATCH /v1/admin/privacy/requests/{id} |
| Review erasure jobs | GET /v1/admin/privacy/erasure-jobs; PATCH /v1/admin/privacy/erasure-jobs/{id} |
| Execute eligible erasure | POST /v1/admin/privacy/erasure-jobs/{id}/execute |
| Approve retention policy | PUT /v1/admin/privacy/retention-policy |
| Incident drafts/evidence | GET/POST /v1/admin/privacy/incidents; PATCH /v1/admin/privacy/incidents/{id} |

Review jobs daily; complete actual corrections/nomination checks/processor deletion work before recording completion. For erasure, eligibility and retention basis must be supported by applicable law and latest processing dates, not just an arbitrary elapsed period. Document backup expiry or suppression on restore; do not assert confirmation until verified. A held organisation's records require review of every member's associated records before enabling automated purge.

## Remaining public-launch gates

1. Set verified `PRIVACY_OPERATOR_NAME` and `PRIVACY_CONTACT_EMAIL` in the API environment; check public notice rendering and mailbox receipt. The brand domain is not evidence that a mailbox exists. Complete remaining notice translations and legal review. Separate consent/legal-basis decisions for account, inference, billing and rights processing must be recorded; acknowledgment alone does not establish all lawful bases.
2. Approve category-specific retention, financial duties and legal holds; independently verify processor/backup deletion and restore suppression. Inventory legacy columns and data (including historical text fields, payment raw payloads, free-text support/audit notes) before claiming comprehensive erasure. Implement deployment-specific purge for additional stores discovered in the inventory.
3. Verify hosting/database/payment/mail/log/backup provider identities, actual locations, recipient details, contracts and transfer restrictions. Code proves use of PostgreSQL, local models and configured Razorpay/Stripe libraries; it does not prove deployment geography or agreements.
4. Establish meaningful adult age assurance or verified guardian consent if required by risk/legal assessment. A checkbox prevents ordinary signup without declaration but does not verify age. Children cannot be supported by the current flow.
5. Verify production TLS, storage/backup encryption, least-privilege DB roles, security access logging/detection, Python dependency scan and incident alerting. Raw API credentials still exist in operational key/telemetry stores and require controlled access and a separate credential-storage migration. Rotate any credentials exposed before this change. The Dockerfile's build-time model-token handling also needs review before a fresh release.
6. Assign yourself/responsible contact to monitor privacy/incident queues. Exercise actual user and Board notification channels with applicable legal timing. Incident drafts and evidence fields are not delivery channels. Do not send notices without appropriate authorization and a verified audience.
7. Deploy API and web together and test real registration, acknowledgment, export, withdrawal, org keys, cancellation, closure and erasure using synthetic accounts. The existing running app images remain unchanged. No production activation was performed.

## Data flow inventory

| Data | Owning store | Purpose / recipient | Evidence needed |
|---|---|---|---|
| Email/name/password hash, adult declaration | PostgreSQL users | Authentication / operator | Hosting region, encryption, retention, operator identity |
| Text/documents | Request memory; possible multipart temporary storage | Local model inference | Temp-file lifecycle, runtime logging, content retention interpretation |
| History and usage metadata | PostgreSQL translation_history/usage_logs/translation_logs | Usage, billing, rate limits | Approved schedule, legal holds, historical columns |
| Key credentials | PostgreSQL api_keys and some telemetry | API authentication | Key-storage migration, access restrictions, rotation |
| Payments/subscriptions | PostgreSQL and configured payment providers | Reconciliation and recurring billing | Actual provider accounts/contracts/regions and legal retention |
| Rights/incident/audit records | PostgreSQL privacy tables/admin_audit_logs | Rights and security | Monitoring owner, limited access, language/legal review |
| Backup/log/observability copies | Deployment-specific, unverified | Resilience/security | Provider inventory, expiry, deletion/restore evidence |

## Verification evidence

- 17 focused FastAPI/unit/source-contract tests passed.
- 13 PostgreSQL integration tests passed against disposable schemas in the local PostgreSQL service. Tests execute the current schema initializer and actual JWT account/role lookup without loading models. Cover export isolation/secrets, withdrawal, closure with financial foreign keys, owned-org closure rejection, stale notices/adult declarations, minimum retention validation, holds, erasure gating and incident notification-evidence gating.
- TypeScript/Vite production build passed; targeted changed-page lint passed; production npm audit reported zero vulnerabilities. Python dependency/infrastructure security audit remains outstanding.
- Browser checks use the locally built source at 127.0.0.1:5174 and synthetic API fixtures. They verify UI behavior, not live API deployment. See output/playwright/dpdp-browser-check.md.

To rerun unit checks: from apps/api, `python -m unittest test_privacy_controls.py test_revenue_path_contracts.py` with FastAPI/httpx installed. PostgreSQL integration: `PRIVACY_TEST_DATABASE_URL` must identify a disposable/local DB; run `python -m unittest test_privacy_postgres.py`. Each test uses its own schema and drops it afterward. No real user records are changed.
