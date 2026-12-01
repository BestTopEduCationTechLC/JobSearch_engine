from backend.app.query_translator import translate


def test_plain_english_has_no_boolean_requirement():
    result = translate("Remote or hybrid backend Python roles paying at least 7000 SGD, no recruitment agencies")
    assert result.country == "Singapore"
    assert set(result.work_mode) == {"remote", "hybrid"}
    assert result.min_salary == 7000


def test_non_singapore_prompt_cannot_change_country():
    result = translate("analyst jobs in Malaysia")
    assert result.country == "Singapore"


def test_missing_salary_is_not_a_filter():
    result = translate("tech jobs")
    assert result.min_salary is None
