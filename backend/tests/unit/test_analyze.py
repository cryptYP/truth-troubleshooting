from __future__ import annotations

import io
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.jobs import JobState
from app.main import app
from app.schemas.report import Report

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr("app.api.analyze._UPLOADS_DIR", tmp_path / "uploads")
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def sample_report() -> Report:
    raw = json.loads((_FIXTURES / "sample_report.json").read_text())
    return Report.model_validate(raw)


@pytest.fixture()
def deck_bytes() -> bytes:
    return b"%PDF-1.4 fake pdf content"


@pytest.fixture()
def transcript_bytes() -> bytes:
    return (_FIXTURES / "sample_transcript.txt").read_bytes()


# ---------------------------------------------------------------------------
# POST /analyze
# ---------------------------------------------------------------------------


def test_analyze_returns_202_and_job_id(client, deck_bytes, transcript_bytes, sample_report):
    async def fake_submit(job_id, deck_path, transcript_path, urls, jobs_dict):
        jobs_dict[job_id] = JobState(status="done", report=sample_report)

    with patch("app.api.analyze.submit_job", side_effect=fake_submit):
        resp = client.post(
            "/analyze",
            files={
                "deck": ("pitch.pdf", io.BytesIO(deck_bytes), "application/pdf"),
                "transcript": ("call.txt", io.BytesIO(transcript_bytes), "text/plain"),
            },
        )

    assert resp.status_code == 202
    body = resp.json()
    assert "job_id" in body
    assert len(body["job_id"]) > 0


def test_analyze_accepts_missing_transcript(client, deck_bytes, sample_report):
    captured_transcript_path: str | None = "unset"

    async def fake_submit(job_id, deck_path, transcript_path, urls, jobs_dict):
        del deck_path, urls
        nonlocal captured_transcript_path
        captured_transcript_path = transcript_path
        jobs_dict[job_id] = JobState(status="done", report=sample_report)

    with patch("app.api.analyze.submit_job", side_effect=fake_submit):
        resp = client.post(
            "/analyze",
            files={"deck": ("pitch.pdf", io.BytesIO(deck_bytes), "application/pdf")},
        )

    assert resp.status_code == 202
    assert captured_transcript_path is None


def test_analyze_rejects_non_pdf_deck(client, transcript_bytes):
    resp = client.post(
        "/analyze",
        files={
            "deck": ("pitch.docx", io.BytesIO(b"fake"), "application/octet-stream"),
            "transcript": ("call.txt", io.BytesIO(transcript_bytes), "text/plain"),
        },
    )
    assert resp.status_code == 400
    assert "PDF" in resp.json()["detail"]


def test_analyze_rejects_invalid_transcript_extension(client, deck_bytes):
    resp = client.post(
        "/analyze",
        files={
            "deck": ("pitch.pdf", io.BytesIO(deck_bytes), "application/pdf"),
            "transcript": ("call.pdf", io.BytesIO(b"fake"), "application/pdf"),
        },
    )
    assert resp.status_code == 400
    assert "transcript" in resp.json()["detail"].lower()


def test_analyze_accepts_vtt_transcript(client, deck_bytes, sample_report):
    async def fake_submit(job_id, deck_path, transcript_path, urls, jobs_dict):
        jobs_dict[job_id] = JobState(status="done", report=sample_report)

    with patch("app.api.analyze.submit_job", side_effect=fake_submit):
        resp = client.post(
            "/analyze",
            files={
                "deck": ("pitch.pdf", io.BytesIO(deck_bytes), "application/pdf"),
                "transcript": ("call.vtt", io.BytesIO(b"WEBVTT\n\n"), "text/vtt"),
            },
        )
    assert resp.status_code == 202


def test_analyze_urls_contract_repeated_fields_only(client, deck_bytes, transcript_bytes):
    captured_urls: list[str] = []

    async def fake_submit(job_id, deck_path, transcript_path, urls, jobs_dict):
        del job_id, deck_path, transcript_path
        captured_urls.extend(urls)
        jobs_dict["fake"] = JobState(status="running")

    with patch("app.api.analyze.submit_job", side_effect=fake_submit):
        ok_resp = client.post(
            "/analyze",
            files={
                "deck": ("pitch.pdf", io.BytesIO(deck_bytes), "application/pdf"),
                "transcript": ("call.txt", io.BytesIO(transcript_bytes), "text/plain"),
            },
            data={"urls": [" https://example.com ", "", "https://github.com/acme/repo"]},
        )

    assert ok_resp.status_code == 202
    assert captured_urls == ["https://example.com", "https://github.com/acme/repo"]

    bad_resp = client.post(
        "/analyze",
        files={
            "deck": ("pitch.pdf", io.BytesIO(deck_bytes), "application/pdf"),
            "transcript": ("call.txt", io.BytesIO(transcript_bytes), "text/plain"),
        },
        data={"urls": "https://a.com\nhttps://b.com"},
    )
    assert bad_resp.status_code == 400
    assert "string[]" in bad_resp.json()["detail"]


def test_analyze_rejects_newline_urls_without_writing_files(client, deck_bytes, transcript_bytes):
    resp = client.post(
        "/analyze",
        files={
            "deck": ("pitch.pdf", io.BytesIO(deck_bytes), "application/pdf"),
            "transcript": ("call.txt", io.BytesIO(transcript_bytes), "text/plain"),
        },
        data={"urls": "https://a.com\nhttps://b.com"},
    )

    assert resp.status_code == 400
    assert "string[]" in resp.json()["detail"]
    from app.api import analyze as analyze_api

    uploads_dir = analyze_api._UPLOADS_DIR
    assert not list(uploads_dir.glob("*"))


# ---------------------------------------------------------------------------
# GET /report/{job_id}
# ---------------------------------------------------------------------------


def test_get_report_404_unknown_job(client):
    resp = client.get("/report/nonexistent-job-id")
    assert resp.status_code == 404


def test_get_report_running(client):
    job_id = "test-running-job"
    app.state.jobs[job_id] = JobState(status="running")
    resp = client.get(f"/report/{job_id}")
    assert resp.status_code == 200
    assert resp.json() == {"status": "running"}


def test_get_report_done(client, sample_report):
    job_id = "test-done-job"
    app.state.jobs[job_id] = JobState(status="done", report=sample_report)
    resp = client.get(f"/report/{job_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "done"
    assert body["report"]["company_name"] == sample_report.company_name


def test_get_report_done_without_report_returns_error_payload(client):
    job_id = "test-done-missing-report"
    app.state.jobs[job_id] = JobState(status="done", report=None)
    resp = client.get(f"/report/{job_id}")
    assert resp.status_code == 200
    assert resp.json() == {"status": "error", "message": "report unavailable"}


def test_get_report_error_uses_message_key(client):
    job_id = "test-error-job"
    app.state.jobs[job_id] = JobState(status="error", error="something went wrong")
    resp = client.get(f"/report/{job_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "error"
    assert body["message"] == "something went wrong"
    assert "error" not in body  # spec §4 uses "message", not "error"


# ---------------------------------------------------------------------------
# Disk persistence (jobs.py)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_report_persisted_to_disk(tmp_path, sample_report):
    from app.jobs import _run_and_persist

    jobs: dict = {}
    reports_dir = tmp_path / "reports"

    async def fake_runner(job_id, deck, transcript, urls, jobs_dict):
        jobs_dict[job_id] = JobState(status="done", report=sample_report)

    with (
        patch("app.jobs._REPORTS_DIR", reports_dir),
        patch("app.agent.runner.run", side_effect=fake_runner),
    ):
        await _run_and_persist("abc123", "/fake/deck.pdf", "/fake/t.txt", [], jobs)

    written = reports_dir / "abc123.json"
    assert written.exists()
    data = json.loads(written.read_text())
    assert data["company_name"] == sample_report.company_name


@pytest.mark.asyncio
async def test_no_disk_write_on_error(tmp_path):
    from app.jobs import _run_and_persist

    jobs: dict = {}
    reports_dir = tmp_path / "reports"

    async def failing_runner(job_id, deck, transcript, urls, jobs_dict):
        jobs_dict[job_id] = JobState(status="error", error="boom")

    with (
        patch("app.jobs._REPORTS_DIR", reports_dir),
        patch("app.agent.runner.run", side_effect=failing_runner),
    ):
        await _run_and_persist("xyz", "/fake/deck.pdf", "/fake/t.txt", [], jobs)

    assert not (reports_dir / "xyz.json").exists()


@pytest.mark.asyncio
async def test_submit_job_sets_running_and_schedules_create_task():
    from app.jobs import submit_job

    jobs: dict = {}

    with patch("app.jobs.asyncio.create_task") as create_task:
        await submit_job("job-1", "/d.pdf", "/t.txt", ["https://example.com"], jobs)

    assert jobs["job-1"].status == "running"
    create_task.assert_called_once()
    scheduled = create_task.call_args.args[0]
    scheduled.close()


@pytest.mark.asyncio
async def test_run_and_persist_sets_error_if_runner_raises(tmp_path):
    from app.jobs import _run_and_persist

    jobs: dict = {}
    reports_dir = tmp_path / "reports"

    with (
        patch("app.jobs._REPORTS_DIR", reports_dir),
        patch("app.agent.runner.run", side_effect=RuntimeError("crash")),
    ):
        await _run_and_persist("broken", "/fake/deck.pdf", "/fake/t.txt", [], jobs)

    assert jobs["broken"].status == "error"
    assert jobs["broken"].error == "crash"
    assert not (reports_dir / "broken.json").exists()
