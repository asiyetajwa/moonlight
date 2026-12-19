"""Parsing of the five cron fields: minute hour day-of-month month day-of-week."""

FIELDS = [
    ("minute", 0, 59),
    ("hour", 0, 23),
    ("day", 1, 31),
    ("month", 1, 12),
    ("weekday", 0, 6),  # 0 = Sunday; 7 is accepted as Sunday too
]

MONTH_NAMES = {n: i for i, n in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
DAY_NAMES = {n: i for i, n in enumerate(["sun", "mon", "tue", "wed", "thu", "fri", "sat"])}

MACROS = {
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
    "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0",
    "@daily": "0 0 * * *",
    "@midnight": "0 0 * * *",
    "@hourly": "0 * * * *",
}


class CronError(ValueError):
    pass


def _value(token, name, low, high):
    t = token.lower()
    if name == "month" and t in MONTH_NAMES:
        return MONTH_NAMES[t]
    if name == "weekday" and t in DAY_NAMES:
        return DAY_NAMES[t]
    if not t.isdigit():
        raise CronError(f"{name}: '{token}' is not a number")
    v = int(t)
    if name == "weekday" and v == 7:
        v = 0
    if not low <= v <= high:
        raise CronError(f"{name}: {v} is outside {low}-{high}")
    return v


def parse_field(text, name, low, high):
    """Return the sorted set of values a field allows. Supports *, lists, ranges and steps."""
    values = set()
    for part in text.split(","):
        if not part:
            raise CronError(f"{name}: empty list item")
        step = 1
        if "/" in part:
            part, step_text = part.split("/", 1)
            if not step_text.isdigit() or int(step_text) == 0:
                raise CronError(f"{name}: bad step '{step_text}'")
            step = int(step_text)
        if part == "*":
            start, end = low, high
        elif "-" in part:
            a, b = part.split("-", 1)
            start, end = _value(a, name, low, high), _value(b, name, low, high)
            if end < start:
                raise CronError(f"{name}: range {part} runs backwards")
        else:
            start = _value(part, name, low, high)
            end = high if step > 1 else start
        values.update(range(start, end + 1, step))
    return sorted(values)


def parse(expression):
    expr = MACROS.get(expression.strip().lower(), expression)
    parts = expr.split()
    if len(parts) != 5:
        raise CronError(f"expected 5 fields, got {len(parts)}")
    out = {}
    for text, (name, low, high) in zip(parts, FIELDS):
        out[name] = parse_field(text, name, low, high)
    out["day_any"] = parts[2] == "*"
    out["weekday_any"] = parts[4] == "*"
    return out
