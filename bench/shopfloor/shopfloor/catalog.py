from dataclasses import dataclass, field


@dataclass
class Product:
    sku: str
    name: str
    price_minor: int
    weight_grams: int = 0
    category: str = "general"
    tags: set = field(default_factory=set)
    active: bool = True
    tax_class: str = "standard"

    def __post_init__(self):
        if not self.sku or not self.sku.strip():
            raise ValueError("sku is required")
        if self.price_minor < 0:
            raise ValueError("price cannot be negative")
        self.sku = self.sku.strip().upper()


@dataclass
class Variant:
    product: Product
    option: str
    price_delta_minor: int = 0
    extra_weight_grams: int = 0

    @property
    def sku(self):
        return f"{self.product.sku}-{self.option.upper()}"

    @property
    def price_minor(self):
        return self.product.price_minor + self.price_delta_minor

    @property
    def weight_grams(self):
        return self.product.weight_grams + self.extra_weight_grams


class Catalog:
    def __init__(self):
        self._items = {}

    def add(self, item):
        if item.sku in self._items:
            raise ValueError(f"duplicate sku {item.sku}")
        self._items[item.sku] = item
        return item

    def get(self, sku):
        return self._items[sku.strip().upper()]

    def __contains__(self, sku):
        return sku.strip().upper() in self._items

    def active(self):
        return [p for p in self._items.values() if getattr(p, "active", getattr(getattr(p, "product", None), "active", True))]

    def by_category(self, category):
        return sorted((p for p in self.active() if getattr(p, "category", None) == category), key=lambda p: p.name)
