"""Order lifecycle. Transitions are explicit; anything else raises."""
from dataclasses import dataclass, field

TRANSITIONS = {
    "pending": {"paid", "cancelled"},
    "paid": {"packed", "refunded", "cancelled"},
    "packed": {"shipped", "refunded"},
    "shipped": {"delivered", "returned"},
    "delivered": {"returned"},
    "returned": {"refunded"},
    "refunded": set(),
    "cancelled": set(),
}


class InvalidTransition(Exception):
    pass


@dataclass
class Order:
    number: str
    total_minor: int
    status: str = "pending"
    history: list = field(default_factory=list)
    refunded_minor: int = 0

    def move(self, new_status, note=""):
        if new_status not in TRANSITIONS.get(self.status, set()):
            raise InvalidTransition(f"{self.status} -> {new_status}")
        self.history.append((self.status, new_status, note))
        self.status = new_status

    def refund(self, amount_minor):
        if amount_minor <= 0:
            raise ValueError("refund must be positive")
        if self.refunded_minor + amount_minor > self.total_minor:
            raise ValueError("refund exceeds what was paid")
        self.refunded_minor += amount_minor
        if self.refunded_minor == self.total_minor and self.status != "refunded":
            self.move("refunded", "full refund")

    @property
    def open(self):
        return self.status not in ("delivered", "refunded", "cancelled")
