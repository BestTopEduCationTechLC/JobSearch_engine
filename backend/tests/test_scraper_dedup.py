from backend.app.scraper_runner import deduplicate_schedule_batches


def test_same_site_and_term_are_deduplicated_across_users():
    schedules = [
        {"id": "a", "filters": {"search_term": "Data Analyst", "sites": ["indeed"]}},
        {"id": "b", "filters": {"search_term": " data   analyst ", "sites": ["indeed"]}},
    ]
    batches = deduplicate_schedule_batches(schedules)
    assert len(batches) == 1
    assert len(next(iter(batches.values()))) == 2
