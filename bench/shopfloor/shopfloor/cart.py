from dataclasses import dataclass, field


@dataclass
class CartLine:
    item: object
    quantity: int

    @property
    def subtotal_minor(self):
        return self.item.price_minor * self.quantity

    @property
    def weight_grams(self):
        return self.item.weight_grams * self.quantity


@dataclass
class Cart:
    currency: str = "USD"
    lines: list = field(default_factory=list)
    coupon_codes: list = field(default_factory=list)
    MAX_QUANTITY = 99

    def add(self, item, quantity=1):
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        for line in self.lines:
            if line.item.sku == item.sku:
                line.quantity = min(self.MAX_QUANTITY, line.quantity + quantity)
                return line
        line = CartLine(item, min(self.MAX_QUANTITY, quantity))
        self.lines.append(line)
        return line

    def set_quantity(self, sku, quantity):
        sku = sku.strip().upper()
        for line in list(self.lines):
            if line.item.sku == sku:
                if quantity <= 0:
                    self.lines.remove(line)
                else:
                    line.quantity = min(self.MAX_QUANTITY, quantity)
                return
        raise KeyError(sku)

    def remove(self, sku):
        self.set_quantity(sku, 0)

    def apply_coupon(self, code):
        code = code.strip().upper()
        if code and code not in self.coupon_codes:
            self.coupon_codes.append(code)

    @property
    def subtotal_minor(self):
        return sum(l.subtotal_minor for l in self.lines)

    @property
    def weight_grams(self):
        return sum(l.weight_grams for l in self.lines)

    @property
    def item_count(self):
        return sum(l.quantity for l in self.lines)

    def is_empty(self):
        return not self.lines
