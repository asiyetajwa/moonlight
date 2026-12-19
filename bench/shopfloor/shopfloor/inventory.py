"""Stock levels and reservations. A reservation holds stock for a checkout for a limited time."""
from dataclasses import dataclass, field
from datetime import timedelta


class OutOfStock(Exception):
    pass


@dataclass
class Reservation:
    id: str
    sku: str
    quantity: int
    expires: object


@dataclass
class Inventory:
    clock: object
    hold_minutes: int = 15
    on_hand: dict = field(default_factory=dict)
    reservations: dict = field(default_factory=dict)
    _next: int = 0

    def receive(self, sku, quantity):
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        self.on_hand[sku] = self.on_hand.get(sku, 0) + quantity

    def _expire(self):
        now = self.clock()
        for rid in [r.id for r in self.reservations.values() if r.expires <= now]:
            del self.reservations[rid]

    def reserved(self, sku):
        self._expire()
        return sum(r.quantity for r in self.reservations.values() if r.sku == sku)

    def available(self, sku):
        return self.on_hand.get(sku, 0) - self.reserved(sku)

    def reserve(self, sku, quantity):
        if quantity > self.available(sku):
            raise OutOfStock(sku)
        self._next += 1
        rid = f"R{self._next}"
        self.reservations[rid] = Reservation(rid, sku, quantity, self.clock() + timedelta(minutes=self.hold_minutes))
        return rid

    def release(self, rid):
        self.reservations.pop(rid, None)

    def commit(self, rid):
        """Turn a reservation into a sale: stock leaves the building."""
        self._expire()
        r = self.reservations.pop(rid, None)
        if r is None:
            raise KeyError(f"reservation {rid} expired or unknown")
        self.on_hand[r.sku] -= r.quantity
        return r

    def low_stock(self, threshold=5):
        return sorted(s for s in self.on_hand if self.available(s) <= threshold)
