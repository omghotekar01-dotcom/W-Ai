# Implementation Matrix

| Requirement | Existing implementation | Missing functionality | Verification |
|---|---|---|---|
| Health API | `GET /health` | Hosted health probe | API smoke tests |
| Task packs | Demo motor pack endpoint | Versioned database-backed packs | Contract tests |
| Task runs | SQLite-backed create/read | Cancel/restart and full transition audit | Workflow tests |
| Observations | Persisted typed observations | Speech/OCR/telemetry provenance adapters | Workflow tests |
| Evidence | Consent-backed metadata | Private upload and malware validation | Contract tests |
| Verification | Demo numeric comparison | Domain rule engine and production models | Unit/workflow tests |
| Submission | State transition to submitted | Idempotency and immutable submission history | Workflow tests |
| Review | Supervisor/admin role gate | Supervisor UI and full audit export | API tests |
| Authentication | Development bearer-token roles | OIDC, password recovery, account lifecycle | Security tests pending |
| Flutter | Explicit demo UI | API/offline integration and native validation | CI tests; physical validation pending |
