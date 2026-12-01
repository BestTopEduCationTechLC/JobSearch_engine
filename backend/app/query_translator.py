from datetime import date
from pydantic import BaseModel, Field

SINGAPORE = "Singapore"

class Filters(BaseModel):
    country: str = SINGAPORE
    search_term: str = "jobs"
    sites: list[str] = Field(default_factory=lambda: ["linkedin", "indeed", "glassdoor", "google"])
    work_mode: list[str] = Field(default_factory=list)
    min_salary: float | None = None
    salary_period: str | None = None
    include_terms: list[str] = Field(default_factory=list)
    exclude_terms: list[str] = Field(default_factory=list)
    refinement_suggestions: list[str] = Field(default_factory=lambda: ["Seniority level", "Contract vs. Permanent"])


def translate(prompt: str) -> Filters:
    text = " ".join(str(prompt or "").lower().split())
    if not text:
        return Filters(search_term="jobs", country=SINGAPORE)

    work_mode = [mode for mode in ("remote", "hybrid") if mode in text]
    include = []
    for word in text.replace("roles", " role ").replace("jobs", " job ").split():
        clean = word.strip(".,;:()[]{}\"'")
        if len(clean) >= 4 and clean not in {"singapore", "remote", "hybrid", "paying", "salary", "least", "recruitment", "agencies", "staffing", "backend", "python", "analyst", "tech", "jobs", "job", "roles", "role"}:
            include.append(clean)

    base = text
    # Keep a predictable keyword-derived search term; no Boolean grammar or LLM is used.
    stop = {"remote", "hybrid", "singapore", "paying", "at", "least", "sgd", "or", "and", "no"}
    words = [w.strip(".,;:()[]{}\"'") for w in text.split() if w.strip(".,;:()[]{}\"'").lower() not in stop]
    search_term = " ".join(words[:8]) or "jobs"

    min_salary = None
    import re
    match = re.search(r"(?:at least|minimum|min)\s+(\d{3,})", text)
    if match:
        min_salary = float(match.group(1))

    exclude = []
    if "no recruitment" in text:
        exclude.append("recruitment agency")
    if "staffing" in text:
        exclude.append("staffing")

    return Filters(
        country=SINGAPORE,
        search_term=search_term,
        work_mode=work_mode,
        min_salary=min_salary,
        salary_period="monthly" if min_salary is not None else None,
        include_terms=include,
        exclude_terms=exclude,
    )
