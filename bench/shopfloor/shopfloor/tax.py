"""Sales tax by region and tax class. Rates are percentages."""

RATES = {
    ("US-CA", "standard"): 7.25,
    ("US-CA", "food"): 0.0,
    ("US-NY", "standard"): 4.0,
    ("US-NY", "clothing"): 0.0,
    ("KE", "standard"): 16.0,
    ("KE", "food"): 0.0,
    ("DE", "standard"): 19.0,
    ("DE", "food"): 7.0,
    ("GB", "standard"): 20.0,
}


def rate(region, tax_class):
    if (region, tax_class) in RATES:
        return RATES[(region, tax_class)]
    return RATES.get((region, "standard"), 0.0)


def line_tax(amount_minor, region, tax_class, inclusive=False):
    r = rate(region, tax_class) / 100
    if inclusive:
        return round(amount_minor - amount_minor / (1 + r))
    return round(amount_minor * r)


def allocate(discount_minor, amounts):
    """Spread a cart-level discount over lines in proportion to their amounts, summing exactly."""
    total = sum(amounts)
    if total == 0:
        return [0] * len(amounts)
    shares = [discount_minor * a // total for a in amounts]
    remainder = discount_minor - sum(shares)
    order = sorted(range(len(amounts)), key=lambda i: amounts[i], reverse=True)
    for i in order[:remainder]:
        shares[i] += 1
    return shares
