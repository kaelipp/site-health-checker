"""Minimal local API around the checker. Run: uvicorn shc.api:app --host 127.0.0.1

Local use only: the endpoint fetches arbitrary URLs it is given, so it must not be exposed publicly."""

from dataclasses import asdict

from fastapi import FastAPI
from pydantic import BaseModel, Field, HttpUrl

from .audit import MAX_PAGES_LIMIT, run_audit

app = FastAPI(title="Site health checker")


class AuditRequest(BaseModel):
    urls: list[HttpUrl] = Field(min_length=1, max_length=MAX_PAGES_LIMIT)
    max_pages: int = Field(default=5, ge=1, le=MAX_PAGES_LIMIT)
    min_interval: float = Field(default=1.0, ge=0, le=10)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/audit")
def audit(req: AuditRequest) -> dict:
    findings = run_audit([str(u) for u in req.urls], min_interval=req.min_interval, max_pages=req.max_pages)
    return {"findings": [asdict(f) for f in findings]}
