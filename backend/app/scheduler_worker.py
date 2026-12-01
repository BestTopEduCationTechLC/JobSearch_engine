from datetime import datetime, timedelta, timezone

from backend.app.scraper_runner import deduplicate_schedule_batches


def due_batches(schedules: list[dict], now: datetime | None = None) -> dict[tuple, list[dict]]:
    now = now or datetime.now(timezone.utc)
    due = [s for s in schedules if s.get("is_active", True) and (not s.get("next_run_at") or datetime.fromisoformat(s["next_run_at"].replace("Z", "+00:00")) <= now)]
    return deduplicate_schedule_batches(due)


def next_run(frequency: str, now: datetime | None = None) -> datetime:
    if frequency not in {"daily", "weekly"}:
        raise ValueError("frequency must be daily or weekly")
    now = now or datetime.now(timezone.utc)
    return now + (timedelta(days=1) if frequency == "daily" else timedelta(days=7))


def run_scheduler_once(repository, scraper):
    """Process a fetched due-schedule set; persistence adapter is injected for deployment."""
    schedules = repository.list_due_schedules(country="Singapore")
    batches = due_batches(schedules)
    outcomes = []
    for key, owners in batches.items():
        filters = dict(owners[0].get("filters") or {})
        filters.update({"country": "Singapore", "sites": [key[1]], "search_term": key[2]})
        result = scraper.run(filters)
        repository.persist_batch_result(key, owners, result)
        outcomes.append({"key": key, "status": result["status"], "job_count": len(result["jobs"])})
    return outcomes
