import hashlib
import logging
import time
from datetime import date
from typing import Any

from jobspy import scrape_jobs

logger = logging.getLogger(__name__)
SINGAPORE = "Singapore"
ALLOWED_SITES = {"indeed", "linkedin", "glassdoor", "google", "zip_recruiter", "bayt", "bdjobs", "naukri"}
DEFAULT_SITES = ["linkedin", "indeed", "glassdoor", "google"]


class SingaporeScraper:
    def __init__(self, scrape_fn=scrape_jobs, retries: int = 2, delay_seconds: float = 1.0):
        self.scrape_fn = scrape_fn
        self.retries = retries
        self.delay_seconds = delay_seconds

    @staticmethod
    def normalize(row: dict[str, Any], site: str) -> dict[str, Any]:
        title = str(row.get("title") or "Untitled").strip()
        company = str(row.get("company") or "").strip() or None
        location = str(row.get("location") or "").strip() or None
        job_url = str(row.get("job_url") or "").strip() or None

        skills = row.get("skills") or []
        if isinstance(skills, str):
            skills = [p.strip() for p in skills.replace("/", ",").split(",") if p.strip()]
        elif isinstance(skills, (list, tuple, set)):
            skills = [str(p).strip() for p in skills if p is not None and str(p).strip()]

        job_type = row.get("job_type")
        job_tags = [site]
        for value in (job_type, row.get("work_from_home_type"), *skills):
            if value:
                job_tags.extend(p.strip().lower() for p in str(value).replace("/", ",").split(",") if p.strip())
        job_tags = list(dict.fromkeys(job_tags))

        stable = str(row.get("id") or job_url or f"{site}:{title}:{company or ''}")
        return {
            "canonical_job_id": hashlib.sha256(stable.encode()).hexdigest(),
            "job_title": title,
            "scraped_at": date.today().isoformat(),
            "job_tags": job_tags,
            "site": site,
            "company": company,
            "location": location,
            "job_url": job_url,
            "job_type": str(job_type).strip() if job_type else None,
            "skills": skills,
            "min_salary": row.get("min_amount"),
            "max_salary": row.get("max_amount"),
            "currency": row.get("currency"),
            "salary_interval": row.get("interval"),
        }

    def run(self, filters: dict[str, Any]) -> dict[str, Any]:
        requested = filters.get("sites") or DEFAULT_SITES
        sites = list(dict.fromkeys(str(s) for s in requested if str(s) in ALLOWED_SITES))
        if not sites:
            raise ValueError("Select at least one supported job board")

        jobs: list[dict[str, Any]] = []
        errors: dict[str, str] = {}
        for site in sites:
            for attempt in range(self.retries + 1):
                try:
                    frame = self.scrape_fn(
                        site_name=site,
                        search_term=str(filters.get("search_term") or "jobs"),
                        location=SINGAPORE,
                        country_indeed=SINGAPORE,
                        is_remote="remote" in (filters.get("work_mode") or []),
                        results_wanted=min(max(int(filters.get("results_wanted", 50)), 1), 100),
                        hours_old=filters.get("hours_old"),
                        fetch_description=True,
                        verbose=0,
                    )
                    board_errors = getattr(frame, "attrs", {}).get("errors", {})
                    if board_errors:
                        value = board_errors.get(site) or board_errors
                        raise RuntimeError(str(value))
                    warnings = getattr(frame, "attrs", {}).get("warnings", {})
                    if warnings:
                        logger.warning("Board scrape warnings: site=%s warnings=%s", site, warnings)

                    for row in frame.to_dict(orient="records"):
                        location = str(row.get("location") or "")
                        # Singapore is pinned by the server search. A missing country in
                        # the display string is not treated as proof of a non-SG listing.
                        normalized = self.normalize(row, site)
                        normalized["country"] = SINGAPORE
                        jobs.append(normalized)
                    break
                except (ValueError, TypeError) as exc:
                    errors[site] = type(exc).__name__
                    logger.warning("Permanent board input error: site=%s code=%s", site, type(exc).__name__)
                    break
                except Exception as exc:
                    if attempt >= self.retries:
                        errors[site] = type(exc).__name__
                        logger.warning("Board scrape failed: site=%s code=%s", site, type(exc).__name__)
                        break
                    time.sleep(self.delay_seconds * (2 ** attempt))

        status = "failed" if errors and not jobs else ("partial" if errors else "succeeded")
        if not jobs and not errors:
            status = "succeeded"
        return {"status": status, "jobs": jobs, "board_errors": errors}
