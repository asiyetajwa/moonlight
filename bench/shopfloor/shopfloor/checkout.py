"""Turn a cart into an order total: discounts, tax, shipping. All amounts are minor units."""
from dataclasses import dataclass

from . import pricing, shipping, tax


@dataclass
class Quote:
    subtotal_minor: int
    discount_minor: int
    tax_minor: int
    shipping_minor: int
    coupon: str = None

    @property
    def total_minor(self):
        return self.subtotal_minor - self.discount_minor + self.tax_minor + self.shipping_minor


def price_cart(cart, region, country, day, tiers=(), coupons=(), bundles=(), tax_inclusive=False):
    if cart.is_empty():
        return Quote(0, 0, 0, 0)
    line_amounts = [l.subtotal_minor for l in cart.lines]
    tier_off = [pricing.tier_discount(l, tiers) for l in cart.lines]
    after_tiers = [a - t for a, t in zip(line_amounts, tier_off)]
    coupon, coupon_off = pricing.best_coupon(cart, coupons, day) if coupons else (None, 0)
    bundle_off = pricing.bundle_discount(cart, bundles)
    cart_level = coupon_off + bundle_off
    allocated = tax.allocate(min(cart_level, sum(after_tiers)), after_tiers)
    taxable = [a - d for a, d in zip(after_tiers, allocated)]
    tax_total = sum(
        tax.line_tax(amount, region, getattr(l.item, "tax_class", "standard"), inclusive=tax_inclusive)
        for amount, l in zip(taxable, cart.lines)
    )
    discount = sum(tier_off) + sum(allocated)
    ship = shipping.quote(country, cart.weight_grams, cart.subtotal_minor - discount)
    return Quote(cart.subtotal_minor, discount, 0 if tax_inclusive else tax_total, ship, coupon.code if coupon else None)
