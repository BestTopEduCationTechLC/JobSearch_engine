from __future__ import annotations

import hashlib
import logging
import time
from datetime import date

from jobspy import scrape_jobs

logger = logging.getLogger(__name__)
ALLOWED_SITES = {"indeed", "linkedin", "glassdoor", "google", "zip_recruiter", "bayt", "bdjobs", "naukri"}

class SingaporeScraper:
    """Singapore-enforcing JobSpy adapter with per-board isolation and capped retries."""
    def __init__(self, scrape_fn=scrape_jobs, retries: int = 2, delay_seconds: float = 1.0):
        self.scrape_fn = scrape_fn
        self.retries = retries
        self.delay_seconds = delay_seconds

    @staticmethod
    def normalize(row: dict, site: str) -> dict:
        title = str(row.get("title") or "Untitled").strip()
        skills = row.get("skills") or ""
        if isinstance(skills, list): skills = ",".join(skills)
        tags = [site]
        for value in (row.get("job_type"), row.get("work_from_home_type"), skills):
            if value:
                tags.extend(part.strip().lower() for part in str(value).replace("/", ",").split(",") if part.strip())
        tags = list(dict.fromkeys(tags))
        url = str(row.get("job_url") or "")
        stable = str(row.get("id") or url or f"{site}:{title}:{row.get('company') or ''}")
        return {
            "canonical_job_id": hashlib.sha256(stable.encode()).hexdigest(),
            "job_title": title,
            "scraped_at": date.today().isoformat(),
            "job_tags": tags,
            "site": site,
            "location": row.get("location"),
            "job_url": url,
            "description": row.get("description"),
            "min_amount": row.get("min_amount"),
            "max_amount": row.get("max_amount"),
            "interval": row.get("interval"),
            "currency": row.get("currency"),
        }

    def run(self, filters: dict) -> dict:
        sites = filters.get("sites") or ["linkedin", "indeed", "glassdoor", "google"]
        sites = list(dict.fromkeys(site for site in sites if site in ALLOWED_SITES))
        if not sites:
            raise ValueError("Select at least one supported job board")
        jobs, errors = [], {}
        for site in sites:
            for attempt in range(self.retries + 1):
                try:
                    frame = self.scrape_fn(
                        site_name=site,
                        search_term=filters.get("search_term") or "jobs",
                        location="Singapore",
                        country_indeed="singapore",
                        is_remote="remote" in (filters.get("work_mode") or []),
                        results_wanted=min(max(int(filters.get("results_wanted", 50)), 1), 100),
                        hours_old=filters.get("hours_old"),
                        fetch_description=True,
                        verbose=0,
                    )
                    for row in frame.to_dict(orient="records"):
                        location = str(row.get("location") or "").lower()
                        if location and "singapore" not in location:
                            continue
                        normalized = self.normalize(row, site)
                        normalized["country"] = "Singapore"
                        jobs.append(normalized)
                    break
                except Exception as exc:  # isolate failing board and bounded retry
                    if attempt >= self.retries:
                        errors[site] = type(exc).__name__
                        logger.warning("Board scrape failed: site=%s code=%s", site, type(exc).__name__)
                    else:
                        time.sleep(self.delay_seconds * (2 ** attempt))
        status = "succeeded" if not errors else ("partial" if jobs else "failed")
        return {"country": "Singapore", "status": status, "jobs": jobs, "board_errors": errors}


def deduplicate_schedule_batches(schedules: list[dict]) -> dict[tuple, list[dict]]:
    batches = {}
    for schedule in schedules:
        filters = schedule.get("filters") or {}
        for site in filters.get("sites") or ["linkedin", "indeed", "glassdoor", "google"]:
            term = " ".join(str(filters.get("search_term") or "jobs").lower().split())
            batches.setdefault(("Singapore", site, term), []).append(schedule)
    return batches
