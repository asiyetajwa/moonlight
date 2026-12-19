"""Plain-English descriptions of cron expressions for the dashboard."""
from .fields import parse, MACROS

DAY_LABELS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
MONTH_LABELS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def clock(hour, minute):
    suffix = "AM" if hour < 12 else "PM"
    h = hour % 12 or 12
    return f"{h}:{minute:02d} {suffix}"


def _join(items):
    if len(items) <= 2:
        return " and ".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def describe(expression):
    spec = parse(expression)
    minutes, hours = spec["minute"], spec["hour"]
    if len(minutes) == 60 and len(hours) == 24:
        when = "Every minute"
    elif len(hours) == 24 and len(minutes) == 1:
        when = f"Every hour at minute {minutes[0]}"
    elif len(minutes) == 1 and len(hours) <= 3:
        when = "At " + _join([clock(h, minutes[0]) for h in hours])
    else:
        when = f"At {len(minutes) * len(hours)} times a day"
    parts = [when]
    if not spec["weekday_any"]:
        days = spec["weekday"]
        if days == [1, 2, 3, 4, 5]:
            parts.append("on weekdays")
        else:
            parts.append("on " + _join([DAY_LABELS[d] for d in days]))
    if not spec["day_any"]:
        parts.append("on day " + _join([str(d) for d in spec["day"]]) + " of the month")
    if len(spec["month"]) < 12:
        parts.append("in " + _join([MONTH_LABELS[m - 1] for m in spec["month"]]))
    return " ".join(parts)


def macro_for(expression):
    norm = " ".join(expression.split())
    for name, expr in MACROS.items():
        if expr == norm and name not in ("@annually", "@midnight"):
            return name
    return None
