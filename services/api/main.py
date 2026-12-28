"""W-Ai original MVP API. No external providers or private source dependencies."""
from __future__ import annotations

import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

APP_VERSION = "0.1.0"
DB_PATH = Path(os.getenv("WAI_DB_PATH", str(Path(__file__).with_name("w_ai.db"))))

app = FastAPI(title="W-Ai API", version=APP_VERSION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("WAI_CORS_ORIGINS", "http://localhost:*").split(","),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
)


class Principal(BaseModel):
    model_config = ConfigDict(frozen=True)
    user_id: str
    role: Literal["worker", "supervisor", "admin"]


class ObservationCreate(BaseModel):
    step_id: str = Field(min_length=1, max_length=100)
    equipment_id: str = Field(min_length=1, max_length=100)
    source_type: Literal["spoken", "vision", "manual", "telemetry"]
    source_id: str = Field(min_length=1, max_length=200)
    metric: str = Field(min_length=1, max_length=100)
    value: float
    unit: str = Field(min_length=1, max_length=20)
    observed_at: datetime
    confidence: float = Field(ge=0, le=1)


class EvidenceCreate(BaseModel):
    media_type: Literal["image/jpeg", "image/png", "image/webp"]
    object_key: str = Field(min_length=1, max_length=500)
    sha256: str = Field(min_length=64, max_length=64)
    capture_time: datetime
    consent: bool


class ReviewCreate(BaseModel):
    decision: Literal["approved", "returned"]
    comment: str = Field(default="", max_length=2000)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS task_runs (
                id TEXT PRIMARY KEY,
                task_pack_id TEXT NOT NULL,
                procedure_version TEXT NOT NULL,
                worker_id TEXT NOT NULL,
                equipment_id TEXT NOT NULL,
                state TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS observations (
                id TEXT PRIMARY KEY,
                task_run_id TEXT NOT NULL,
                step_id TEXT NOT NULL,
                equipment_id TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source_id TEXT NOT NULL,
                metric TEXT NOT NULL,
                value REAL NOT NULL,
                unit TEXT NOT NULL,
                observed_at TEXT NOT NULL,
                confidence REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(task_run_id) REFERENCES task_runs(id)
            );
            CREATE TABLE IF NOT EXISTS evidence (
                id TEXT PRIMARY KEY,
                task_run_id TEXT NOT NULL,
                media_type TEXT NOT NULL,
                object_key TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                capture_time TEXT NOT NULL,
                consent INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(task_run_id) REFERENCES task_runs(id)
            );
            CREATE TABLE IF NOT EXISTS reviews (
                id TEXT PRIMARY KEY,
                task_run_id TEXT NOT NULL,
                reviewer_id TEXT NOT NULL,
                decision TEXT NOT NULL,
                comment TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(task_run_id) REFERENCES task_runs(id)
            );
            CREATE TABLE IF NOT EXISTS verifications (
                id TEXT PRIMARY KEY,
                task_run_id TEXT NOT NULL,
                rule_version TEXT NOT NULL,
                status TEXT NOT NULL,
                observation_ids TEXT NOT NULL,
                reason_code TEXT NOT NULL,
                explanation TEXT NOT NULL,
                requires_review INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(task_run_id) REFERENCES task_runs(id)
            );
            CREATE TABLE IF NOT EXISTS idempotency (
                key TEXT PRIMARY KEY,
                endpoint TEXT NOT NULL,
                response TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


def principal(
    authorization: str | None = Header(default=None),
) -> Principal:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer authentication required")
    token = authorization.removeprefix("Bearer ").strip()
    mapping = {
        os.getenv("WAI_WORKER_TOKEN", "demo-worker-token"): "worker",
        os.getenv("WAI_SUPERVISOR_TOKEN", "demo-supervisor-token"): "supervisor",
        os.getenv("WAI_ADMIN_TOKEN", "demo-admin-token"): "admin",
    }
    role = mapping.get(token)
    if role is None:
        raise HTTPException(status_code=401, detail="Invalid bearer token")
    return Principal(user_id=f"{role}-demo", role=role)


def row_dict(row: sqlite3.Row) -> dict:
    return dict(row)


def get_task(task_run_id: str) -> sqlite3.Row:
    with connect() as conn:
        row = conn.execute("SELECT * FROM task_runs WHERE id = ?", (task_run_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Task run not found")
    return row


def require_worker(principal: Principal = Depends(principal), task_run_id: str = "") -> Principal:
    return principal


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "w-ai-api", "version": APP_VERSION}


@app.get("/v1/task-packs")
def task_packs(current: Principal = Depends(principal)) -> dict:
    del current
    return {
        "task_packs": [{
            "id": "motor-inspection-demo",
            "title": "Motor inspection demonstration",
            "procedure_version": "0.1",
            "language": ["English", "Hindi", "Marathi"],
            "safety_notice": "Demonstration only. Always use approved supervision and procedures.",
        }]
    }


@app.post("/v1/task-runs", status_code=201)
def create_task_run(
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current: Principal = Depends(principal),
) -> dict:
    if current.role not in ("worker", "admin"):
        raise HTTPException(status_code=403, detail="Worker role required")
    if idempotency_key:
        with connect() as conn:
            existing = conn.execute(
                "SELECT response FROM idempotency WHERE key=? AND endpoint=?",
                (idempotency_key, "/v1/task-runs"),
            ).fetchone()
            if existing:
                import json
                return JSONResponse(status_code=201, content=json.loads(existing["response"]))
    task_id = str(uuid.uuid4())
    now = utc_now()
    with connect() as conn:
        conn.execute(
            """INSERT INTO task_runs
               (id, task_pack_id, procedure_version, worker_id, equipment_id, state, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (task_id, "motor-inspection-demo", "0.1", current.user_id, "motor-M01", "assigned", now, now),
        )
    payload = {
        "id": task_id,
        "task_pack_id": "motor-inspection-demo",
        "procedure_version": "0.1",
        "worker_id": current.user_id,
        "equipment_id": "motor-M01",
        "state": "assigned",
        "created_at": now,
    }
    if idempotency_key:
        import json
        with connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO idempotency(key, endpoint, response, created_at) VALUES (?, ?, ?, ?)",
                (idempotency_key, "/v1/task-runs", json.dumps(payload), now),
            )
    del request
    return payload


@app.post("/v1/task-runs/{task_run_id}/observations", status_code=201)
def add_observation(
    task_run_id: str,
    payload: ObservationCreate,
    current: Principal = Depends(principal),
) -> dict:
    task = get_task(task_run_id)
    if current.role not in ("worker", "admin") or (
        current.role == "worker" and task["worker_id"] != current.user_id
    ):
        raise HTTPException(status_code=403, detail="Not authorized for this task")
    if task["state"] not in ("assigned", "in_progress", "awaiting_evidence", "awaiting_clarification"):
        raise HTTPException(status_code=409, detail="Task is not accepting observations")
    observation_id = str(uuid.uuid4())
    now = utc_now()
    with connect() as conn:
        conn.execute(
            """INSERT INTO observations
               (id, task_run_id, step_id, equipment_id, source_type, source_id, metric, value, unit, observed_at, confidence, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                observation_id, task_run_id, payload.step_id, payload.equipment_id,
                payload.source_type, payload.source_id, payload.metric, payload.value,
                payload.unit, payload.observed_at.isoformat(), payload.confidence, now,
            ),
        )
        conn.execute(
            "UPDATE task_runs SET state=?, updated_at=? WHERE id=?",
            ("in_progress", now, task_run_id),
        )
    return {"id": observation_id, "task_run_id": task_run_id, "created_at": now}


@app.post("/v1/task-runs/{task_run_id}/evidence", status_code=201)
def add_evidence(
    task_run_id: str,
    payload: EvidenceCreate,
    current: Principal = Depends(principal),
) -> dict:
    task = get_task(task_run_id)
    if current.role not in ("worker", "admin") or (
        current.role == "worker" and task["worker_id"] != current.user_id
    ):
        raise HTTPException(status_code=403, detail="Not authorized for this task")
    if not payload.consent:
        raise HTTPException(status_code=422, detail="Evidence consent is required")
    evidence_id = str(uuid.uuid4())
    now = utc_now()
    with connect() as conn:
        conn.execute(
            """INSERT INTO evidence
               (id, task_run_id, media_type, object_key, sha256, capture_time, consent, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                evidence_id, task_run_id, payload.media_type, payload.object_key,
                payload.sha256, payload.capture_time.isoformat(), 1, now,
            ),
        )
        conn.execute(
            "UPDATE task_runs SET state=?, updated_at=? WHERE id=?",
            ("in_progress", now, task_run_id),
        )
    return {"id": evidence_id, "task_run_id": task_run_id, "created_at": now}


@app.post("/v1/task-runs/{task_run_id}/verify")
def verify_observations(task_run_id: str, current: Principal = Depends(principal)) -> dict:
    task = get_task(task_run_id)
    if current.role not in ("worker", "supervisor", "admin"):
        raise HTTPException(status_code=403, detail="Insufficient role")
    if current.role == "worker" and task["worker_id"] != current.user_id:
        raise HTTPException(status_code=403, detail="Not authorized for this task")
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM observations WHERE task_run_id=? ORDER BY created_at",
            (task_run_id,),
        ).fetchall()
        evidence_count = conn.execute(
            "SELECT COUNT(*) AS count FROM evidence WHERE task_run_id=?",
            (task_run_id,),
        ).fetchone()["count"]
    by_metric: dict[str, list[sqlite3.Row]] = {}
    for row in rows:
        by_metric.setdefault(row["metric"], []).append(row)
    status = "missing"
    reason_code = "missing_evidence"
    explanation = "Required evidence is missing. Human review is required."
    observation_ids: list[str] = []
    if evidence_count == 0:
        status = "missing"
    elif "temperature_c" not in by_metric:
        status = "missing"
        reason_code = "missing_observation"
        explanation = "Comparable temperature observations are missing."
    else:
        observations = by_metric["temperature_c"]
        spoken = [row for row in observations if row["source_type"] == "spoken"]
        manual = [row for row in observations if row["source_type"] in ("vision", "manual")]
        if not spoken or not manual:
            status = "uncertain"
            reason_code = "missing_comparable_source"
            explanation = "A spoken and visual/manual observation are needed for comparison."
        else:
            observation_ids = [row["id"] for row in (spoken[-1], manual[-1])]
            difference = abs(spoken[-1]["value"] - manual[-1]["value"])
            if spoken[-1]["unit"].lower() != manual[-1]["unit"].lower():
                status = "uncertain"
                reason_code = "unit_mismatch"
                explanation = "Units differ; normalize values before comparison."
            elif difference <= 1:
                status = "consistent"
                reason_code = "within_demo_tolerance"
                explanation = "The readings agree within the demo-only 1 degree tolerance."
            else:
                status = "contradiction"
                reason_code = "numeric_disagreement"
                explanation = "The readings differ by more than the demo-only tolerance."
    now = utc_now()
    verification_id = str(uuid.uuid4())
    with connect() as conn:
        conn.execute(
            """INSERT INTO verifications
               (id, task_run_id, rule_version, status, observation_ids, reason_code, explanation, requires_review, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                verification_id, task_run_id, "demo-temperature-v1", status,
                ",".join(observation_ids), reason_code, explanation, 1, now,
            ),
        )
        conn.execute(
            "UPDATE task_runs SET state=?, updated_at=? WHERE id=?",
            (
                "awaiting_clarification" if status in ("contradiction", "uncertain")
                else "awaiting_evidence" if status == "missing"
                else "in_progress",
                now,
                task_run_id,
            ),
        )
    return {
        "id": verification_id,
        "status": status,
        "reason_code": reason_code,
        "explanation": explanation,
        "requires_review": True,
        "demo_only": True,
    }


@app.post("/v1/task-runs/{task_run_id}/submit")
def submit_task(task_run_id: str, current: Principal = Depends(principal)) -> dict:
    task = get_task(task_run_id)
    if current.role not in ("worker", "admin") or (
        current.role == "worker" and task["worker_id"] != current.user_id
    ):
        raise HTTPException(status_code=403, detail="Not authorized for this task")
    if task["state"] not in ("in_progress", "awaiting_clarification"):
        raise HTTPException(status_code=409, detail="Task is not ready to submit")
    now = utc_now()
    with connect() as conn:
        conn.execute(
            "UPDATE task_runs SET state=?, updated_at=? WHERE id=?",
            ("submitted", now, task_run_id),
        )
    return {"id": task_run_id, "state": "submitted", "submitted_at": now}


@app.post("/v1/task-runs/{task_run_id}/reviews")
def review_task(task_run_id: str, payload: ReviewCreate, current: Principal = Depends(principal)) -> dict:
    task = get_task(task_run_id)
    if current.role not in ("supervisor", "admin"):
        raise HTTPException(status_code=403, detail="Supervisor role required")
    if task["state"] != "submitted":
        raise HTTPException(status_code=409, detail="Only submitted tasks can be reviewed")
    now = utc_now()
    review_id = str(uuid.uuid4())
    with connect() as conn:
        conn.execute(
            """INSERT INTO reviews(id, task_run_id, reviewer_id, decision, comment, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (review_id, task_run_id, current.user_id, payload.decision, payload.comment, now),
        )
        conn.execute(
            "UPDATE task_runs SET state=?, updated_at=? WHERE id=?",
            (payload.decision, now, task_run_id),
        )
    return {"id": review_id, "task_run_id": task_run_id, "decision": payload.decision}


@app.get("/v1/task-runs/{task_run_id}/report")
def task_report(task_run_id: str, current: Principal = Depends(principal)) -> dict:
    task = get_task(task_run_id)
    if current.role == "worker" and task["worker_id"] != current.user_id:
        raise HTTPException(status_code=403, detail="Not authorized for this task")
    with connect() as conn:
        observations = [row_dict(row) for row in conn.execute(
            "SELECT * FROM observations WHERE task_run_id=? ORDER BY created_at", (task_run_id,)
        ).fetchall()]
        evidence = [row_dict(row) for row in conn.execute(
            "SELECT * FROM evidence WHERE task_run_id=? ORDER BY created_at", (task_run_id,)
        ).fetchall()]
        verifications = [row_dict(row) for row in conn.execute(
            "SELECT * FROM verifications WHERE task_run_id=? ORDER BY created_at", (task_run_id,)
        ).fetchall()]
        reviews = [row_dict(row) for row in conn.execute(
            "SELECT * FROM reviews WHERE task_run_id=? ORDER BY created_at", (task_run_id,)
        ).fetchall()]
    return {
        "task": row_dict(task),
        "observations": observations,
        "evidence": evidence,
        "verifications": verifications,
        "reviews": reviews,
        "demo_only": True,
    }
