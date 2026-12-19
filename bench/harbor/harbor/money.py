from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP

CURRENCY_DIGITS = {"USD": 2, "EUR": 2, "GBP": 2, "JPY": 0, "KES": 2, "BHD": 3}


def to_minor(amount, currency):
    """Convert a decimal amount to integer minor units (cents), rounding half up."""
    digits = CURRENCY_DIGITS[currency]
    q = Decimal(str(amount)).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
    return int(q.scaleb(digits))


def from_minor(minor, currency):
    digits = CURRENCY_DIGITS[currency]
    return Decimal(minor).scaleb(-digits)


def format_money(minor, currency):
    digits = CURRENCY_DIGITS[currency]
    sign = "-" if minor < 0 else ""
    value = from_minor(abs(minor), currency)
    whole, _, frac = f"{value:.{digits}f}".partition(".")
    groups = []
    while len(whole) > 3:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    groups.insert(0, whole)
    text = ",".join(groups)
    if digits:
        text += "." + frac
    return f"{sign}{text} {currency}"


def split_evenly(minor, parts):
    """Split minor units into `parts` integers that sum to the original, larger shares first."""
    if parts <= 0:
        raise ValueError("parts must be positive")
    base, rest = divmod(minor, parts)
    return [base + 1 if i < rest else base for i in range(parts)]


def bankers_round(amount, digits=2):
    return Decimal(str(amount)).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_EVEN)
