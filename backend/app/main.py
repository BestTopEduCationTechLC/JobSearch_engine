from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .auth import verify_bearer
from .query_translator import Filters, translate
from .scraper_runner import SingaporeScraper

app = FastAPI(title="JobSearch Singapore API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])


class TranslateRequest(BaseModel):
    prompt: str = ""


class SearchRequest(BaseModel):
    prompt: str = ""
    sites: list[str] = Field(default_factory=lambda: ["linkedin", "indeed", "glassdoor", "google"])
    results_wanted: int = 50
    hours_old: int | None = None


@app.get("/health")
def health():
    return {"status": "ok", "country": "Singapore"}


@app.post("/api/query/translate")
def query_translate(payload: TranslateRequest, authorization: str | None = Header(default=None)):
    verify_bearer(authorization)
    filters = translate(payload.prompt)
    return filters.model_dump()


@app.post("/api/search")
def search(payload: SearchRequest, authorization: str | None = Header(default=None)):
    claims = verify_bearer(authorization)
    filters = translate(payload.prompt).model_dump()
    filters["sites"] = payload.sites
    filters["results_wanted"] = payload.results_wanted
    filters["hours_old"] = payload.hours_old
    filters["country"] = "Singapore"
    result = SingaporeScraper().run(filters)
    return {"user_id": claims["sub"], "country": "Singapore", **result}
