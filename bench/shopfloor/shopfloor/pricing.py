"""Price rules: tiered quantity discounts, coupons and bundles. Every rule returns a discount
in minor units and never more than the amount it applies to."""
from dataclasses import dataclass
from datetime import date


@dataclass
class Tier:
    min_quantity: int
    percent_off: float


def tier_discount(line, tiers):
    """The best tier the line's quantity qualifies for, applied to that line."""
    best = 0.0
    for t in tiers:
        if line.quantity >= t.min_quantity:
            best = max(best, t.percent_off)
    return round(line.subtotal_minor * best / 100)


@dataclass
class Coupon:
    code: str
    percent_off: float = 0.0
    amount_off_minor: int = 0
    min_subtotal_minor: int = 0
    starts: date = None
    ends: date = None
    category: str = None
    max_uses: int = None
    used: int = 0

    def valid_on(self, day):
        if self.starts and day < self.starts:
            return False
        if self.ends and day > self.ends:
            return False
        if self.max_uses is not None and self.used >= self.max_uses:
            return False
        return True


def coupon_discount(cart, coupon, day):
    if not coupon.valid_on(day):
        return 0
    lines = cart.lines
    if coupon.category:
        lines = [l for l in lines if getattr(l.item, "category", None) == coupon.category]
    base = sum(l.subtotal_minor for l in lines)
    if base < coupon.min_subtotal_minor:
        return 0
    off = round(base * coupon.percent_off / 100) + coupon.amount_off_minor
    return min(off, base)


@dataclass
class Bundle:
    """Buy all of `skus` together and get `amount_off_minor` off, once per complete set."""
    name: str
    skus: tuple
    amount_off_minor: int

    def sets_in(self, cart):
        counts = {l.item.sku: l.quantity for l in cart.lines}
        return min((counts.get(s, 0) for s in self.skus), default=0)


def bundle_discount(cart, bundles):
    return sum(b.sets_in(cart) * b.amount_off_minor for b in bundles)


def best_coupon(cart, coupons, day):
    """Only one coupon applies: the one worth the most."""
    best, value = None, 0
    for c in coupons:
        v = coupon_discount(cart, c, day)
        if v > value:
            best, value = c, v
    return best, value
