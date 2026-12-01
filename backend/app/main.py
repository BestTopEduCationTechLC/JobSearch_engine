import asyncio
import os
import time
from collections import defaultdict, deque
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from backend.app.auth import get_current_user_id
from backend.app.query_parser import fallback_keyword_query, parse_plain_english_query
from backend.app.scraper_runner import SingaporeScraper

app = FastAPI(title="JobSearch Singapore API", version="1.0")
_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_RATE = int(os.getenv("API_REQUESTS_PER_MINUTE", "30"))
_SCRAPER = SingaporeScraper()

class QueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)

class SearchRequest(BaseModel):
    query: str | None = Field(default=None, max_length=1000)
    filters: dict[str, Any] | None = None
    sites: list[str] | None = None
    results_wanted: int = Field(default=50, ge=1, le=100)

def rate_limit(user_id: str):
    now = time.monotonic()
    bucket = _BUCKETS[user_id]
    while bucket and now - bucket[0] > 60: bucket.popleft()
    if len(bucket) >= _RATE: raise HTTPException(status_code=429, detail="Rate limit exceeded")
    bucket.append(now)

def validated_filters(raw: dict) -> dict:
    filters = dict(raw)
    filters["country"] = "Singapore"
    filters["search_term"] = str(filters.get("search_term") or "jobs")[:200]
    filters["sites"] = filters.get("sites") or ["linkedin", "indeed", "glassdoor", "google"]
    filters["work_mode"] = [m for m in filters.get("work_mode", []) if m in {"remote", "hybrid", "onsite"}]
    return filters

@app.get("/health")
def health():
    return {"status": "ok", "country": "Singapore"}

@app.post("/api/parse-query")
def parse_query(body: QueryRequest, user_id: str = Depends(get_current_user_id)):
    rate_limit(user_id)
    try:
        parsed = parse_plain_english_query(body.query)
    except Exception:
        parsed = fallback_keyword_query(body.query)
    return parsed.model_dump()

@app.post("/api/scrape/run")
def run_search(body: SearchRequest, user_id: str = Depends(get_current_user_id)):
    rate_limit(user_id)
    filters = validated_filters(body.filters or parse_plain_english_query(body.query or "jobs").model_dump())
    if body.sites: filters["sites"] = body.sites
    filters["results_wanted"] = body.results_wanted
    outcome = _SCRAPER.run(filters)
    # Salary is a soft ranking preference: undisclosed salaries are retained.
    floor = filters.get("min_salary")
    jobs = outcome["jobs"]
    if floor is not None:
        def rank(job):
            amount = job.get("min_amount")
            return 0 if amount is not None and float(amount) >= float(floor) else (1 if amount is None else 2)
        jobs.sort(key=rank)
    return {"country": "Singapore", "status": outcome["status"], "jobs": jobs, "board_errors": outcome["board_errors"]}

@app.get("/api/schedules/due")
def schedules_due(user_id: str = Depends(get_current_user_id)):
    # Operational endpoint reserved for authenticated diagnostics; scheduler runs in worker context.
    return {"user_id": user_id, "country": "Singapore", "status": "worker-managed"}
