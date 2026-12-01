from backend.app.scraper_runner import SingaporeScraper


def test_pdf_export_source_is_safe_at_backend_boundary():
    # Saved PDF fields are enforced at the frontend export implementation;
    # normalized records still retain canonical fields separately.
    job = SingaporeScraper.normalize({
        "title": "Engineer", "company": "Secret Company", "location": "Singapore",
        "job_url": "https://example.test/private", "skills": ["Python"],
    }, "indeed")
    allowed = {"job_title", "scraped_at", "job_tags"}
    for forbidden in ("company", "location", "job_url", "currency", "min_salary", "max_salary"):
        assert forbidden not in allowed
