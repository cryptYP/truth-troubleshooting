from __future__ import annotations

import uuid
from pathlib import Path

import structlog
from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.params import File, Form

from app.jobs import JobState, submit_job

log = structlog.get_logger(__name__)

router = APIRouter()

_UPLOADS_DIR = Path(__file__).resolve().parents[3] / "storage" / "uploads"

_DECK_EXTENSIONS = {".pdf"}
_TRANSCRIPT_EXTENSIONS = {".txt", ".md", ".vtt"}


@router.post("/analyze", status_code=202)
async def analyze(
    request: Request,
    deck: UploadFile = File(...),
    transcript: UploadFile | None = File(default=None),
    urls: list[str] | None = Form(default=None),
) -> dict:
    deck_suffix = Path(deck.filename or "").suffix.lower()
    if deck_suffix not in _DECK_EXTENSIONS:
        raise HTTPException(status_code=400, detail="deck must be a PDF (.pdf)")

    if transcript is not None:
        transcript_suffix = Path(transcript.filename or "").suffix.lower()
        if transcript_suffix not in _TRANSCRIPT_EXTENSIONS:
            raise HTTPException(status_code=400, detail="transcript must be .txt, .md, or .vtt")

    raw_urls = urls or []
    if any("\n" in url or "\r" in url for url in raw_urls):
        raise HTTPException(
            status_code=400,
            detail=(
                "urls must be provided as repeated form fields (string[]), "
                "not newline-delimited text"
            ),
        )

    url_list = [url.strip() for url in raw_urls if url.strip()]

    job_id = str(uuid.uuid4())
    job_dir = _UPLOADS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    deck_path = job_dir / (deck.filename or "deck.pdf")
    transcript_path: Path | None = None

    deck_path.write_bytes(await deck.read())
    if transcript is not None:
        transcript_path = job_dir / (transcript.filename or "transcript.txt")
        transcript_path.write_bytes(await transcript.read())

    log.info("analyze.submitted", job_id=job_id)
    await submit_job(
        job_id,
        str(deck_path),
        str(transcript_path) if transcript_path else None,
        url_list,
        request.app.state.jobs,
    )

    return {"job_id": job_id}


@router.get("/report/{job_id}")
async def get_report(job_id: str, request: Request) -> dict:
    job: JobState | None = request.app.state.jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")

    if job.status == "running":
        return {"status": "running"}
    if job.status == "error":
        return {"status": "error", "message": job.error or "data insufficient"}
    if job.report is None:
        return {"status": "error", "message": "report unavailable"}
    return {"status": "done", "report": job.report.model_dump()}
