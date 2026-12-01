import pandas as pd

from backend.app.scraper_runner import SingaporeScraper


def test_singapore_arguments_are_locked():
    def fake_scrape(**kwargs):
        assert kwargs["location"] == "Singapore"
        assert kwargs["country_indeed"] == "Singapore"
        return pd.DataFrame([{
            "title": "Python Engineer",
            "company": "Example Pte Ltd",
            "location": "Central Singapore",
            "job_url": "https://example.test/job/1",
            "job_type": "fulltime",
            "skills": ["Python", "SQL"],
            "min_amount": None,
            "max_amount": None,
            "currency": "SGD",
            "interval": "monthly",
        }])

    result = SingaporeScraper(scrape_fn=fake_scrape, retries=0).run({
        "search_term": "python", "sites": ["linkedin"], "country": "Malaysia"
    })
    assert result["status"] == "succeeded"
    assert result["jobs"][0]["location"] == "Central Singapore"


def test_dataframe_attrs_errors_mark_failed_board():
    def fake_scrape(**kwargs):
        frame = pd.DataFrame()
        frame.attrs["errors"] = {kwargs["site_name"]: "HTTP 429"}
        return frame

    result = SingaporeScraper(scrape_fn=fake_scrape, retries=0).run({"sites": ["linkedin"]})
    assert result["status"] == "failed"
    assert "linkedin" in result["board_errors"]


def test_skills_and_location_normalize():
    row = SingaporeScraper.normalize({
        "title": "Backend Engineer", "company": "Example",
        "location": "Jurong West", "job_url": "https://example.test/job",
        "job_type": "contract", "skills": "Python, Go",
    }, "indeed")
    assert row["company"] == "Example"
    assert row["location"] == "Jurong West"
    assert "contract" in row["job_tags"]
    assert "python" in row["job_tags"]


def test_unsupported_board_is_rejected():
    def fake_scrape(**kwargs):
        raise AssertionError("unsupported board should not be called")

    result = SingaporeScraper(scrape_fn=fake_scrape, retries=0).run({"sites": ["unknown-board"]})
    assert result["status"] == "failed"


def test_one_board_error_does_not_hide_successful_board():
    def fake_scrape(**kwargs):
        if kwargs["site_name"] == "linkedin":
            frame = pd.DataFrame()
            frame.attrs["errors"] = {"linkedin": "blocked"}
            return frame
        return pd.DataFrame([{"title": "Engineer", "company": "Example", "location": "Singapore", "job_url": "https://example.test"}])

    result = SingaporeScraper(scrape_fn=fake_scrape, retries=0).run({"sites": ["linkedin", "indeed"]})
    assert result["status"] == "partial"
    assert len(result["jobs"]) == 1
