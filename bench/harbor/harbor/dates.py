import calendar
from datetime import date, timedelta


def add_months(d, months):
    """Add calendar months, clamping the day to the end of the target month."""
    month_index = d.month - 1 + months
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def is_business_day(d, holidays=()):
    return d.weekday() < 5 and d not in holidays


def add_business_days(d, days, holidays=()):
    step = 1 if days >= 0 else -1
    remaining = abs(days)
    current = d
    while remaining:
        current += timedelta(days=step)
        if is_business_day(current, holidays):
            remaining -= 1
    return current


def business_days_between(start, end, holidays=()):
    """Count business days in the half-open range [start, end)."""
    if end < start:
        return -business_days_between(end, start, holidays)
    count = 0
    current = start
    while current < end:
        if is_business_day(current, holidays):
            count += 1
        current += timedelta(days=1)
    return count


def quarter_of(d):
    return (d.month - 1) // 3 + 1


def iso_week_label(d):
    year, week, _ = d.isocalendar()
    return f"{year}-W{week:02d}"
