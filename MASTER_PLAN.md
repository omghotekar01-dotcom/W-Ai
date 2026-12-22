# W-Ai — Master Engineering Plan

Status: proposed baseline, 2026-12-22. Owner: W-Ai team. Target: EY Techathon 7.0 Mission 2. This document is the implementation contract, not a claim of completed features or official competition compliance.

## 1. Product vision
A voice-first, multilingual field-work copilot that guides workers through approved tasks, checks spoken observations against visual evidence and optional machine telemetry, flags contradictions, and creates a traceable report for human review. Initial demonstration: industrial motor inspection. Generalize through configurable task packs, not hard-coded motor logic. Core must operate on an ordinary smartphone without external hardware; ESP32 and AR are optional extensions. Never certify equipment safety or autonomously actuate machinery.

## 2. Scope and boundaries
- Worker: choose assigned task, speak in Hindi/Marathi/English or code-mixed language, capture evidence, receive clarification, review and submit.
- Supervisor: manage approved procedures, review evidence and discrepancies, approve or return reports, export audit records.
- Offline: cache task packs, draft observations and evidence; synchronize idempotently when connectivity returns.
- No automatic approval of hazardous work; uncertain or missing evidence requires human review.
- No use or inspection of O-AGENT or QUANT.
- Source repositories remain unchanged. Destination is W-Ai only.
- W-Ai is currently public; do not transfer private source, assets, credentials or internal documentation until publication authorization and competition reuse rules are confirmed. A new repository or rewritten code does not establish originality. Record licenses, authorship and provenance. Public-safe original scaffolding may proceed now.

## 3. Architecture
```mermaid
flowchart TD
  A[Flutter worker app] --> B[FastAPI gateway]
  B --> C[Task state machine]
  B --> D[Speech adapters]
  B --> E[Vision and OCR adapters]
  B --> F[Optional sensor gateway]
  D --> G[Structured observations]
  E --> G
  F --> G
  C --> H[Evidence verification]
  G --> H
  H --> I[Clarify or escalate]
  H --> J[Evidence dossier]
  J --> K[Supervisor web app]
  B --> L[(PostgreSQL)]
  B --> M[Private object storage]
```

## 4. Technology decisions
| Layer | Proposed stack | Rationale / fallback |
|---|---|---|
| Mobile | Flutter, Dart, Riverpod, camera, local SQLite | Android first; iOS after device validation |
| Web | Next.js, TypeScript, accessible responsive components | Supervisor workflow |
| API | Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic | Typed contracts and migrations |
| Data | PostgreSQL, optional pgvector | Relational evidence and approved procedure retrieval |
| Auth | Supabase Auth or equivalent OIDC | Role-based access; local development adapter |
| Storage | S3-compatible private bucket | Signed URLs, retention controls |
| Speech | Provider adapters for AI4Bharat/Sarvam/Whisper; VAD via Silero | Evaluate actual language/noise accuracy before selection |
| TTS | Indian-language provider adapter, OS fallback | Accessible spoken prompts |
| Vision | OpenCV, OCR via PaddleOCR, optional multimodal model adapter | Deterministic extraction where feasible |
| Reasoning | Structured-output LLM adapter, deterministic policy engine | Model output is untrusted; no direct actuation |
| Graph | NetworkX initially | Evidence links and optional machine dependencies |
| IoT | ESP32 serial gateway; optional authenticated MQTT | Hardware optional, explicit freshness |
| AR | Optional Unity integration only after core passes | Avoid camera contention; 2D fallback |
| QA | pytest, Flutter tests, Playwright, GitHub Actions | Reproducible regression and CI |
| Deployment | Docker Compose locally; managed container and DB in production | Provider selection after budget and privacy review |

No provider keys in Git. Pin versions after compatibility tests. Do not assume free-tier availability or model performance.

## 5. Source audit and reuse plan
Inspect NEXORA for inspection flows, camera ownership, AR lifecycle, sensor schemas, firmware, model assets and tests. Inspect CARTOGRAPHER for provider abstractions, structured reasoning, tool approvals, retries and independent verification. Inspect MYOVISION AI for camera frame handling, permissions, inference scheduling and visual overlays. Inspect MAYVORA for graph traversal, digital twin relationships and analytics. These are candidate capabilities, not confirmed reusable files. For each candidate record source repository, branch, commit, path, license, contributor permission, dependencies, tests, vulnerabilities, adaptation plan and competition eligibility. Prefer narrow interfaces and independently tested components; do not import entire applications. Exclude secrets, datasets with personal information, private logs and unlicensed models. If reuse is prohibited, implement original competition-specific functionality from requirements and permitted public libraries.

## 6. User workflow
1. Authenticate and choose role; worker selects language and assigned task.
2. Load approved versioned procedure and display required safety prerequisites.
3. Worker speaks observation; preserve transcript, language, timestamp and confidence.
4. Ask for confirmation of uncertain numbers, units or negations.
5. Capture image only with consent; associate it with task step and equipment ID.
6. OCR/vision extracts visible observations; retain source reference and confidence.
7. Optional telemetry adapter attaches fresh calibrated readings with units and timestamps.
8. Normalize observations and compare only comparable quantities from the same equipment and time window.
9. Classify as consistent, contradiction, missing, stale or uncertain; never infer success from missing evidence.
10. Ask a targeted clarification or recapture; escalate unresolved or safety-critical issues.
11. Generate evidence-linked draft report; worker reviews and submits.
12. Supervisor reviews, returns or approves report; preserve immutable history.
13. Export report and audit metadata; enforce retention and deletion policies.

Example: spoken 75 C versus visible 57 C is a contradiction only when both refer to the same measurement, equipment and relevant time. Do not average or silently correct. Ask the worker to verify. Example is synthetic, not measured performance.

## 7. Data and API contracts
Entities: User, Role, Equipment, TaskPack, ProcedureVersion, TaskRun, StepRun, Evidence, Observation, Verification, Clarification, Review, AuditEvent, SensorReading.
Observation: id, task_run_id, step_id, equipment_id, source_type, source_id, metric, value, unit, observed_at, confidence, quality_status, provenance.
Evidence: id, media_type, object_key, sha256, capture_time, consent, retention_until.
Verification: rule_version, status, observation_ids, reason_code, explanation, requires_review.
Task states: assigned -> in_progress -> awaiting_evidence/awaiting_clarification -> submitted -> under_review -> approved/returned; cancellation is audited. Server validates transitions.
API: GET /health; GET /v1/task-packs; POST /v1/task-runs; POST /v1/task-runs/{id}/observations; POST /v1/task-runs/{id}/evidence; POST /v1/task-runs/{id}/verify; POST /v1/task-runs/{id}/submit; POST /v1/task-runs/{id}/reviews; GET /v1/task-runs/{id}/report. Use versioned schemas, request IDs, pagination, idempotency keys and explicit errors. Authenticate all non-health production endpoints.

## 8. Hardware integration
Reference bench configuration supplied by team: ESP32 DevKit V1, ADXL345 acceleration, INA219 current/voltage, DS18B20 temperature. Hardware documentation and sketch are unvalidated; keep private pending publication authorization. Implement a serial parser and simulator separately, with timestamp, device identity, units, validity and freshness. Never represent simulated data as real. Validate actual pinout, supply, stall current, isolation and calibration with a qualified supervisor before energizing. No remote motor control in MVP. Acceleration includes gravity; derive vibration metrics only after validating sample rate, mounting and filtering.

## 9. UI/UX
Worker screens: onboarding/language, assignments, task overview, voice capture, evidence camera, clarification, step checklist, report preview, offline sync status. Supervisor screens: overview, task pack editor, evidence review, discrepancy queue, equipment history, audit export. Large touch targets, clear contrast, accessible labels, text alternatives to voice, no reliance on color alone. Explicit simulated/stale/disconnected labels. Camera permission denial and network failure must have recoverable flows. Test narrow Android screens and desktop.

## 10. Sequential implementation gates
Each phase ends with a reviewable commit, tests and updated status. Do not mark complete without evidence.
| Phase | Work | Exit gate |
|---|---|---|
| 00 | Commit master plan, verify destination, resolve public/private and competition rules | Plan versioned; publication boundary documented |
| 01 | Read-only source audit, inventory branches/files/licenses/tests | Candidate matrix with exact provenance |
| 02 | Scaffold monorepo, API, mobile/web skeleton, env examples, CI | Local health endpoint and smoke tests |
| 03 | Domain schemas, DB migrations, auth and RBAC | CRUD, authorization and migration tests |
| 04 | Task pack engine, versioning, state machine | Invalid transitions rejected; restart recovery |
| 05 | Speech adapters, VAD, language selection, transcript confirmation | Recorded consented language fixtures and failure handling |
| 06 | Camera capture, secure uploads, OCR/vision extraction | Permission, invalid image, low-confidence tests |
| 07 | Evidence verification, normalization, contradiction/missing/stale rules | Deterministic unit and adversarial tests |
| 08 | Grounded reasoning and approved procedure retrieval | Schema validation, injection resistance, citations, fallback |
| 09 | Worker end-to-end mobile workflow and offline sync | Android device walkthrough, duplicate prevention |
| 10 | Supervisor dashboard and review/report export | Role isolation and complete audit trail |
| 11 | Optional ESP32 adapter and calibration workflow | Simulator tests plus real bench validation when available |
| 12 | Optional graph/digital twin and AR | Correct equipment mapping, camera lifecycle, non-AR fallback |
| 13 | Security, accessibility, performance, recovery | Threat model, dependency scan, load and offline tests |
| 14 | Evaluation and benchmark | Reproducible fixtures, raw results, baseline comparison |
| 15 | Deployment, APK and demo | Staging smoke tests, signed build process, rollback |
| 16 | Competition submission | Official requirements mapped, truthful evidence, team approval |

## 11. Repository layout
```text
W-Ai/
  MASTER_PLAN.md
  README.md
  apps/worker/
  apps/supervisor/
  services/api/
  services/sensor_gateway/
  packages/contracts/
  task_packs/
  tests/fixtures/
  evaluation/
  infra/
  docs/architecture/
  docs/provenance/
  docs/security/
  .github/workflows/
```

## 12. Testing and evaluation
Unit tests: units, numeric extraction, evidence matching, confidence, stale detection, state transitions. Integration: API/database, provider timeout, signed uploads, auth, duplicate retries, offline synchronization. E2E: complete task, contradiction, missing evidence, return/review, permission denial, device disconnect. Security: prompt injection in images/transcripts, cross-tenant access, oversized uploads, secret scanning, malicious files, replay. Accessibility: screen reader, contrast, touch target and text scaling.
Proposed evaluation: 200 labeled scenarios stratified by language, noise, lighting, missing/contradictory evidence and optional telemetry; keep held-out test set separate. Compare voice-only, vision-only and multimodal variants on same fixtures. Report task completion, contradiction precision/recall/F1, false acceptance, abstention, word error rate, latency p50/p95, cost per task and human intervention. Initial engineering targets (not measured): contradiction recall >=90%, false acceptance <=5%, p95 online response <=8 seconds under specified test conditions. Revise after pilot; safety-critical cases always require human review. Report confidence intervals, hardware/model versions, failures and raw anonymized results. Never invent results.

## 13. Security and operations
Least privilege, role checks server-side, encrypted transport, private media storage, short-lived signed URLs, consent and deletion, secret manager, audit logs without raw sensitive content, dependency pinning, rate limits, retries with bounded backoff, timeouts, circuit breakers, backups and restore tests. Model output cannot execute arbitrary tools. Separate dev/staging/prod; simulated providers visibly labeled. No face recognition or covert worker monitoring. Monitor errors, latency, provider cost, queue depth and sensor freshness.

## 14. Competition and delivery
Confirm official Mission 2 task pack, scoring, deadlines, mandatory platforms, eligibility and reuse/publication rules. Maintain requirements traceability and provenance. Round 1: problem research, user personas, solution, architecture, wireframes, feasibility, differentiation, implementation plan and evidence of any actual prototype. Later rounds: working app, dashboard, deployment instructions, APK, demo video, benchmark report, limitations and source disclosures. Do not claim official approval, validated hardware or achieved metrics without evidence.

## 15. Working rules
Use small reviewable commits; update plan and changelog; never modify reference repositories; no access to excluded personal projects; do not publish private code/assets without permission; do not bypass competition rules; do not fabricate tests. Record decisions, blockers and next action. Prefer smartphone MVP before optional AR/IoT. Initial status: repository access verified; source audit, implementation, testing and competition clarification pending.
