"""Staff roles. Each role grants a set of actions; owners can do everything."""

ROLES = {
    "viewer": {"orders.read", "products.read"},
    "support": {"orders.read", "orders.refund_small", "products.read", "customers.read"},
    "fulfilment": {"orders.read", "orders.pack", "orders.ship", "products.read", "inventory.adjust"},
    "manager": {"orders.read", "orders.refund_small", "orders.refund_large", "orders.cancel", "products.read",
                "products.write", "customers.read", "inventory.adjust", "reports.read"},
    "owner": {"*"},
}

SMALL_REFUND_LIMIT_MINOR = 10000


def allowed(roles, action):
    granted = set()
    for r in roles:
        granted |= ROLES.get(r, set())
    return "*" in granted or action in granted


def can_refund(roles, amount_minor):
    if amount_minor <= SMALL_REFUND_LIMIT_MINOR:
        return allowed(roles, "orders.refund_small") or allowed(roles, "orders.refund_large")
    return allowed(roles, "orders.refund_large")
