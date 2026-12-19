"""Sales reports for the morning dashboard."""
from collections import defaultdict


def revenue_by_day(orders):
    """Net revenue per day: paid totals minus refunds, cancelled orders excluded."""
    out = defaultdict(int)
    for o in orders:
        if o["status"] == "cancelled":
            continue
        out[o["day"]] += o["total_minor"] - o.get("refunded_minor", 0)
    return dict(sorted(out.items()))


def average_order_value(orders):
    counted = [o for o in orders if o["status"] != "cancelled"]
    if not counted:
        return 0
    return round(sum(o["total_minor"] for o in counted) / len(counted))


def top_products(lines, n=5):
    qty = defaultdict(int)
    for line in lines:
        qty[line["sku"]] += line["quantity"]
    return sorted(qty.items(), key=lambda kv: (-kv[1], kv[0]))[:n]


def refund_rate(orders):
    paid = [o for o in orders if o["status"] != "cancelled" and o["total_minor"] > 0]
    if not paid:
        return 0.0
    return sum(o.get("refunded_minor", 0) for o in paid) / sum(o["total_minor"] for o in paid)
