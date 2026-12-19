from datetime import date, datetime, timedelta

import pytest

from shopfloor import cart, catalog, checkout, inventory, notify, orders, permissions, pricing, reports, search, shipping, tax


def lamp():
    return catalog.Product("lamp-01", "Desk Lamp", 2500, 800, "lighting", {"sale"})


def test_product_sku_normalised():
    assert lamp().sku == "LAMP-01"


def test_cart_merges_lines():
    c = cart.Cart()
    p = lamp()
    c.add(p, 1)
    c.add(p, 2)
    assert c.item_count == 3 and c.subtotal_minor == 7500


def test_cart_remove():
    c = cart.Cart()
    c.add(lamp(), 1)
    c.remove("LAMP-01")
    assert c.is_empty()


def test_tier_discount():
    c = cart.Cart()
    line = c.add(lamp(), 10)
    assert pricing.tier_discount(line, [pricing.Tier(5, 10), pricing.Tier(10, 20)]) == 5000


def test_coupon_percent():
    c = cart.Cart()
    c.add(lamp(), 2)
    cp = pricing.Coupon("SAVE10", percent_off=10)
    assert pricing.coupon_discount(c, cp, date(2026, 12, 19)) == 500


def test_allocate_two_equal_lines():
    assert tax.allocate(100, [500, 500]) == [50, 50]


def test_tax_rate_fallback():
    assert tax.rate("KE", "electronics") == 16.0


def test_shipping_bands():
    assert shipping.quote("DE", 400, 1000) == 1400
    assert shipping.quote("US", 400, 9000) == 0


def test_checkout_simple():
    c = cart.Cart()
    c.add(lamp(), 1)
    q = checkout.price_cart(c, "KE", "KE", date(2026, 12, 19))
    assert q.tax_minor == 400 and q.shipping_minor == 3000 and q.total_minor == 5900


def test_inventory_reserve_and_commit():
    now = [datetime(2026, 12, 19, 10)]
    inv = inventory.Inventory(clock=lambda: now[0])
    inv.receive("LAMP-01", 3)
    rid = inv.reserve("LAMP-01", 2)
    assert inv.available("LAMP-01") == 1
    inv.commit(rid)
    assert inv.on_hand["LAMP-01"] == 1


def test_order_flow():
    o = orders.Order("1001", 5000)
    o.move("paid")
    o.move("packed")
    with pytest.raises(orders.InvalidTransition):
        o.move("pending")


def test_search():
    items = [lamp(), catalog.Product("bulb", "LED Bulb", 300, 50, "lighting")]
    assert [p.sku for p in search.search(items, "category:lighting price<1000")] == ["BULB"]


def test_permissions():
    assert permissions.can_refund(["support"], 5000)
    assert not permissions.can_refund(["support"], 50000)


def test_reports():
    os_ = [{"day": "d1", "status": "paid", "total_minor": 1000}, {"day": "d1", "status": "cancelled", "total_minor": 999}]
    assert reports.revenue_by_day(os_) == {"d1": 1000}


def test_notify_missing_value():
    with pytest.raises(KeyError):
        notify.render("refund", first_name="Ana")
