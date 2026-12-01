import pytest
from backend.app.query_parser import parse_plain_english_query


def test_plain_english_extracts_preferences_and_salary():
    result = parse_plain_english_query("Remote or hybrid backend Python roles in Singapore paying at least 7000 SGD, no recruitment agencies")
    assert result.country == "Singapore"
    assert result.min_salary == 7000
    assert {"remote", "hybrid"}.issubset(set(result.work_mode))
    assert result.exclude_terms


def test_ambiguous_prompt_does_not_invent_exclusions():
    result = parse_plain_english_query("tech jobs")
    assert result.country == "Singapore"
    assert result.min_salary is None
    assert result.exclude_terms == []
    assert result.refinement_suggestions


def test_country_cannot_be_overridden():
    result = parse_plain_english_query("Python engineer in Australia")
    assert result.country == "Singapore"
    assert result.notice
