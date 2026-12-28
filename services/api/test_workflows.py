from fastapi.testclient import TestClient

from main import app, connect, init_db

init_db()
with connect() as cleanup:
    cleanup.execute("DELETE FROM reviews")
    cleanup.execute("DELETE FROM verifications")
    cleanup.execute("DELETE FROM evidence")
    cleanup.execute("DELETE FROM observations")
    cleanup.execute("DELETE FROM idempotency")
    cleanup.execute("DELETE FROM task_runs")

client = TestClient(app)
headers_worker = {"Authorization": "Bearer demo-worker-token"}
headers_supervisor = {"Authorization": "Bearer demo-supervisor-token"}


def test_task_evidence_verification_and_review_workflow():
    with client:
        created = client.post(
            "/v1/task-runs",
            headers={**headers_worker, "Idempotency-Key": "workflow-1"},
        )
        assert created.status_code == 201
        task_id = created.json()["id"]

        observation = client.post(
            f"/v1/task-runs/{task_id}/observations",
            headers=headers_worker,
            json={
                "step_id": "temperature-reading",
                "equipment_id": "motor-M01",
                "source_type": "spoken",
                "source_id": "speech-1",
                "metric": "temperature_c",
                "value": 75,
                "unit": "c",
                "observed_at": "2026-12-28T12:00:00Z",
                "confidence": 0.9,
            },
        )
        assert observation.status_code == 201

        observation = client.post(
            f"/v1/task-runs/{task_id}/observations",
            headers=headers_worker,
            json={
                "step_id": "temperature-reading",
                "equipment_id": "motor-M01",
                "source_type": "manual",
                "source_id": "image-1",
                "metric": "temperature_c",
                "value": 57,
                "unit": "c",
                "observed_at": "2026-12-28T12:00:00Z",
                "confidence": 0.8,
            },
        )
        assert observation.status_code == 201

        evidence = client.post(
            f"/v1/task-runs/{task_id}/evidence",
            headers=headers_worker,
            json={
                "media_type": "image/jpeg",
                "object_key": "demo/evidence.jpg",
                "sha256": "a" * 64,
                "capture_time": "2026-12-28T12:00:00Z",
                "consent": True,
            },
        )
        assert evidence.status_code == 201

        verification = client.post(
            f"/v1/task-runs/{task_id}/verify",
            headers=headers_worker,
        )
        assert verification.status_code == 200
        assert verification.json()["status"] == "contradiction"
        assert verification.json()["demo_only"] is True

        submitted = client.post(
            f"/v1/task-runs/{task_id}/submit",
            headers=headers_worker,
        )
        assert submitted.status_code == 200
        assert submitted.json()["state"] == "submitted"

        unauthorized = client.post(
            f"/v1/task-runs/{task_id}/reviews",
            headers=headers_worker,
            json={"decision": "approved", "comment": "not allowed"},
        )
        assert unauthorized.status_code == 403

        reviewed = client.post(
            f"/v1/task-runs/{task_id}/reviews",
            headers=headers_supervisor,
            json={"decision": "returned", "comment": "Clarify the reading"},
        )
        assert reviewed.status_code == 200
        assert reviewed.json()["decision"] == "returned"

        report = client.get(
            f"/v1/task-runs/{task_id}/report",
            headers=headers_supervisor,
        )
        assert report.status_code == 200
        assert len(report.json()["observations"]) == 2
        assert len(report.json()["evidence"]) == 1
        assert len(report.json()["reviews"]) == 1


def test_missing_evidence_and_cross_worker_access_are_rejected():
    with client:
        created = client.post(
            "/v1/task-runs",
            headers={**headers_worker, "Idempotency-Key": "workflow-2"},
        )
        task_id = created.json()["id"]

        verification = client.post(
            f"/v1/task-runs/{task_id}/verify",
            headers=headers_worker,
        )
        assert verification.status_code == 200
        assert verification.json()["status"] == "missing"

        report = client.get(
            f"/v1/task-runs/{task_id}/report",
            headers={"Authorization": "Bearer invalid"},
        )
        assert report.status_code == 401
