import pandas as pd

from backend.app.scraper_runner import SingaporeScraper


def test_jobspy_15_board_failures_are_reported_from_dataframe_attrs():
    def fake_scrape(**kwargs):
        assert kwargs["location"] == "Singapore"
        assert kwargs["country_indeed"] == "Singapore"
        frame = pd.DataFrame()
        frame.attrs["errors"] = {kwargs["site_name"]: "response status code 429"}
        return frame

    result = SingaporeScraper(scrape_fn=fake_scrape, retries=0).run({"sites": ["indeed"]})
    assert result["status"] == "failed"
    assert result["board_errors"] == {"indeed": "RuntimeError"}


def test_jobspy_15_accepts_updated_jobpost_field_shape():
    class Frame:
        attrs = {"errors": {}}

        @staticmethod
        def to_dict(orient):
            assert orient == "records"
            return [{
                "id": "seek-1",
                "site": "seek",
                "title": "Engineer",
                "company": "Example",
                "location": "Singapore",
                "job_url": "https://example.test/job/1",
                "job_type": "fulltime",
                "skills": ["Python", "SQL"],
                "min_amount": None,
                "max_amount": None,
                "currency": None,
                "interval": None,
            }]

    def fake_scrape(**kwargs):
        return Frame()

    result = SingaporeScraper(scrape_fn=fake_scrape, retries=0).run({"sites": ["seek"]})
    assert result["status"] == "succeeded"
    assert result["jobs"][0]["job_title"] == "Engineer"
    assert "python" in result["jobs"][0]["job_tags"]
