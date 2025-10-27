from __future__ import annotations
from fastapi.applications import FastAPI
from app.data import JobData

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from .data import JobData


data: JobData = JobData()
app: FastAPI = FastAPI()


class LookupRequest(BaseModel):
    query: str


@app.post("/lookup", response_class=PlainTextResponse)
async def lookup(request: LookupRequest) -> PlainTextResponse:
    query: str = request.query.strip()
    if not query:
        return PlainTextResponse(content="no available job")

    description: str | None = data.find_family_description(candidate=query)
    if description:
        return PlainTextResponse(content=description)

    jobs: list[str] = data.jobs_for_tag(candidate=query)
    if jobs:
        return PlainTextResponse(content="\n".join(jobs))

    return PlainTextResponse(content="no available job")


@app.get("/healthz", response_class=PlainTextResponse)
async def healthz() -> PlainTextResponse:
    return PlainTextResponse("ok")
