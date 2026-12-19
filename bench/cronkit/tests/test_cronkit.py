from datetime import datetime, timedelta

import pytest

from cronkit import calendar_view, describe, fields, jobs, schedule


def test_parse_star():
    spec = fields.parse("* * * * *")
    assert len(spec["minute"]) == 60 and spec["day_any"]


def test_parse_list_and_names():
    spec = fields.parse("0,30 9 * jan mon")
    assert spec["minute"] == [0, 30] and spec["month"] == [1] and spec["weekday"] == [1]


def test_bad_field():
    with pytest.raises(fields.CronError):
        fields.parse("61 * * * *")


def test_next_run_simple():
    assert schedule.next_run("30 9 * * *", datetime(2026, 12, 19, 8, 0)) == datetime(2026, 12, 19, 9, 30)


def test_matches():
    assert schedule.matches("0 12 * * *", datetime(2026, 12, 19, 12, 0))


def test_describe_daily():
    assert describe.describe("0 9 * * *") == "At 9:00 AM"


def test_job_requires_valid_expression():
    with pytest.raises(fields.CronError):
        jobs.Job("x", "bad")


def test_history_success_rate():
    h = jobs.History()
    t = datetime(2026, 1, 1)
    h.add(jobs.Run("a", t, t + timedelta(minutes=1), True))
    h.add(jobs.Run("a", t, t + timedelta(minutes=1), False))
    assert h.success_rate("a") == 0.5


def test_by_day():
    t = datetime(2026, 1, 1, 9)
    assert list(calendar_view.by_day([t, t + timedelta(days=1)]).keys())[0] == t.date()
