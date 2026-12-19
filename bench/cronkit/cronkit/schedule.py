"""Find the next and previous run times of a cron expression."""
from datetime import datetime, timedelta

from .fields import parse

MAX_YEARS = 5


def _day_matches(spec, d):
    weekday = (d.weekday() + 1) % 7  # Python Monday=0 -> cron Sunday=0
    day_ok = d.day in spec["day"]
    weekday_ok = weekday in spec["weekday"]
    # Classic cron: when both day-of-month and day-of-week are restricted, either may match.
    if not spec["day_any"] and not spec["weekday_any"]:
        return day_ok or weekday_ok
    return day_ok and weekday_ok


def matches(expression, when):
    spec = parse(expression) if isinstance(expression, str) else expression
    return (when.minute in spec["minute"] and when.hour in spec["hour"]
            and when.month in spec["month"] and _day_matches(spec, when))


def next_run(expression, after):
    """The first matching minute strictly after `after` (seconds are dropped)."""
    spec = parse(expression)
    t = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
    limit = after + timedelta(days=366 * MAX_YEARS)
    while t <= limit:
        if t.month not in spec["month"]:
            t = (t.replace(day=1, hour=0, minute=0) + timedelta(days=32)).replace(day=1)
            continue
        if not _day_matches(spec, t):
            t = t.replace(hour=0, minute=0) + timedelta(days=1)
            continue
        if t.hour not in spec["hour"]:
            t = t.replace(minute=0) + timedelta(hours=1)
            continue
        if t.minute not in spec["minute"]:
            t += timedelta(minutes=1)
            continue
        return t
    raise ValueError("no run time within the search window")


def next_runs(expression, after, count):
    out = []
    t = after
    for _ in range(count):
        t = next_run(expression, t)
        out.append(t)
    return out


def previous_run(expression, before):
    """The last matching minute strictly before `before`."""
    spec = parse(expression)
    t = before.replace(second=0, microsecond=0)
    if t == before:
        t -= timedelta(minutes=1)
    limit = before - timedelta(days=366 * MAX_YEARS)
    while t >= limit:
        if matches(spec, t):
            return t
        t -= timedelta(minutes=1)
    raise ValueError("no run time within the search window")


def runs_between(expression, start, end):
    """Every run time in [start, end)."""
    out = []
    t = start - timedelta(minutes=1)
    while True:
        t = next_run(expression, t)
        if t >= end:
            return out
        out.append(t)
