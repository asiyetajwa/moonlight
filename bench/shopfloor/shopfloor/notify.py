"""Customer email text. Templates use {placeholders}; missing values are an error, not a blank."""
import string

TEMPLATES = {
    "order_paid": "Hi {first_name}, thanks for order {number}. We received {total}.",
    "order_shipped": "Good news {first_name}: order {number} is on its way. Expect it in {days_low} to {days_high} days.",
    "refund": "Hi {first_name}, we refunded {amount} for order {number}.",
}


def placeholders(template):
    return {name for _, name, _, _ in string.Formatter().parse(template) if name}


def render(kind, **values):
    template = TEMPLATES[kind]
    missing = placeholders(template) - set(values)
    if missing:
        raise KeyError(f"missing values: {', '.join(sorted(missing))}")
    return template.format(**values)


def money(minor, currency="USD"):
    return f"{currency} {minor / 100:,.2f}"
