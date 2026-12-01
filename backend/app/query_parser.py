import re
from pydantic import BaseModel, Field

COUNTRY = "Singapore"
DEFAULT_SITES = ["linkedin", "indeed", "glassdoor", "google"]
AGENCY_TERMS = ("recruitment agency", "recruitment agencies", "agency", "agencies", "recruiter", "recruiters", "staffing", "headhunter")

class ParsedFilter(BaseModel):
    country: str = Field(default=COUNTRY, pattern="^Singapore$")
    search_term: str
    sites: list[str] = Field(default_factory=lambda: DEFAULT_SITES.copy())
    work_mode: list[str] = Field(default_factory=list)
    min_salary: int | None = None
    salary_period: str | None = None
    include_terms: list[str] = Field(default_factory=list)
    exclude_terms: list[str] = Field(default_factory=list)
    refinement_suggestions: list[str] = Field(default_factory=list)
    notice: str | None = None
    keyword_derived_fallback: bool = False


def parse_plain_english_query(prompt: str) -> ParsedFilter:
    """Deterministic, conservative NL extraction; country can never be changed by input."""
    text = re.sub(r"\s+", " ", str(prompt or "").strip())[:1000]
    lower = text.lower()
    work_mode = []
    if re.search(r"\b(remote|work from home|wfh)\b", lower): work_mode.append("remote")
    if re.search(r"\bhybrid\b", lower): work_mode.append("hybrid")

    salary_match = re.search(r"(?:at least|minimum|min(?:imum)?|from|paying(?: at least)?|salary(?: of)?)?\s*(?:s\$|sgd\s*|\$)?(\d{1,3}(?:,\d{3})+|\d{4,7})\s*(k|sgd|s\$|per month|monthly|/mo|per year|yearly|/yr)?\b", lower)
    min_salary = int(salary_match.group(1).replace(",", "")) if salary_match else None
    if salary_match and salary_match.group(2) == "k": min_salary = min_salary * 1000
    salary_period = "yearly" if salary_match and salary_match.group(2) in {"per year", "yearly", "/yr"} else ("monthly" if min_salary is not None else None)

    exclude_terms = []
    exclusion_clause = re.search(r"\b(?:no|without|exclude|excluding|avoid)\b(.{0,100})", lower)
    if exclusion_clause:
        clause = exclusion_clause.group(1)
        for term in AGENCY_TERMS:
            if term in clause and term not in exclude_terms: exclude_terms.append(term)
        # Preserve simple explicit "no X" phrases without guessing on unrelated text.
        for match in re.findall(r"\bno\s+([a-z][a-z -]{1,35})", clause):
            phrase = re.split(r"\b(?:in|for|with|paying|remote|hybrid)\b", match)[0].strip()
            if phrase and phrase not in exclude_terms: exclude_terms.append(phrase)

    cleaned = lower
    cleaned = re.sub(r"\b(?:singapore|in singapore|remote|hybrid|work from home|wfh|at least|minimum|min|from|paying|salary|sgd|s\$|per month|monthly|per year|yearly|no recruitment agencies|no recruitment agency|no agencies|no agency|without agencies|without agency|avoid agencies)\b", " ", cleaned)
    if salary_match: cleaned = cleaned.replace(salary_match.group(0), " ")
    cleaned = re.sub(r"[^a-z0-9+#.\-\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    stop = {"a", "an", "the", "and", "or", "not", "for", "to", "of", "in", "on", "with", "no", "without", "exclude", "excluding", "avoid", "jobs", "job", "roles", "role", "position", "positions"}
    words = [word for word in cleaned.split() if word not in stop]
    search_term = " ".join(words[:8]) or "jobs"
    include_terms = list(dict.fromkeys(words[:8]))
    notice = "Searches are restricted to Singapore; location and work-mode phrases are treated as local preferences." if re.search(r"\b(australia|canada|india|indonesia|malaysia|united states|usa|uk|united kingdom)\b", lower) else None
    suggestions = ["Seniority level", "Contract vs. Permanent", "Specific skills"] if len(words) < 3 else []
    return ParsedFilter(country=COUNTRY, search_term=search_term, work_mode=work_mode, min_salary=min_salary, salary_period=salary_period, include_terms=include_terms, exclude_terms=sorted(set(exclude_terms)), refinement_suggestions=suggestions, notice=notice)


def fallback_keyword_query(prompt: str) -> ParsedFilter:
    parsed = parse_plain_english_query(prompt)
    parsed.keyword_derived_fallback = True
    return parsed
