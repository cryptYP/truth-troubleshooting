from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import structlog

from app.schemas.report import Report

log = structlog.get_logger(__name__)

JobStatus = Literal["running", "done", "error"]

_REPORTS_DIR = Path(__file__).resolve().parents[2] / "storage" / "reports"


@dataclass
class JobState:
    status: JobStatus = "running"
    report: Report | None = None
    error: str | None = None


async def _run_and_persist(
    job_id: str,
    deck_path: str,
    transcript_path: str | None,
    urls: list[str],
    jobs_dict: dict[str, JobState],
) -> None:
    from app.agent import runner  # local import to avoid circular at module load

    try:
        await runner.run(job_id, deck_path, transcript_path, urls, jobs_dict)
    except Exception as exc:
        jobs_dict[job_id] = JobState(status="error", error=str(exc))
        log.error("jobs.run_failed", job_id=job_id, error=str(exc))

    job = jobs_dict.get(job_id)
    if job and job.status == "done" and job.report:
        _REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        report_path = _REPORTS_DIR / f"{job_id}.json"
        report_path.write_text(job.report.model_dump_json())
        log.info("jobs.report_persisted", job_id=job_id)


async def submit_job(
    job_id: str,
    deck_path: str,
    transcript_path: str | None,
    urls: list[str],
    jobs_dict: dict[str, JobState],
) -> None:
    jobs_dict[job_id] = JobState(status="running")
    asyncio.create_task(_run_and_persist(job_id, deck_path, transcript_path, urls, jobs_dict))
