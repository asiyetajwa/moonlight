from dataclasses import dataclass, field

from .money import split_evenly


@dataclass
class Line:
    description: str
    unit_minor: int
    quantity: int = 1
    tax_rate: float = 0.0  # e.g. 0.16 for 16%

    def subtotal(self):
        return self.unit_minor * self.quantity

    def tax(self):
        return round(self.subtotal() * self.tax_rate)


@dataclass
class Invoice:
    currency: str
    lines: list = field(default_factory=list)
    discount_percent: float = 0.0

    def add(self, line):
        self.lines.append(line)
        return self

    def subtotal(self):
        return sum(l.subtotal() for l in self.lines)

    def discount(self):
        return round(self.subtotal() * self.discount_percent / 100)

    def tax(self):
        # Tax is charged on the discounted amount, spread across lines by their share.
        sub = self.subtotal()
        if sub == 0:
            return 0
        factor = (sub - self.discount()) / sub
        return sum(round(l.tax() * factor) for l in self.lines)

    def total(self):
        return self.subtotal() - self.discount() + self.tax()

    def installments(self, count):
        return split_evenly(self.total(), count)
