"""Token and cost ledger. Costs are computed from the token counts Nexus returns and the
per-model prices in prices.json (USD per million tokens, from Fireworks' public pricing page).
A routed model with no listed price is priced at the highest listed rate, so cost is never
under-reported."""
import json
import pathlib

PRICES = json.loads((pathlib.Path(__file__).parent / "prices.json").read_text())


def price_for(model):
    table = PRICES["models"]
    key = model.split("/")[-1].lower()
    for name, p in table.items():
        if name.lower() == key or name.lower() in key:
            return p, name
    worst = max(table.values(), key=lambda p: p["input"] + p["output"])
    return worst, "unlisted (priced at the highest listed rate)"


class Ledger:
    def __init__(self):
        self.calls = []

    def record(self, **call):
        price, priced_as = price_for(call["routed_model"])
        call["priced_as"] = priced_as
        call["usd"] = (call["prompt_tokens"] * price["input"] + call["completion_tokens"] * price["output"]) / 1e6
        self.calls.append(call)

    def totals(self):
        return {
            "calls": len(self.calls),
            "prompt_tokens": sum(c["prompt_tokens"] for c in self.calls),
            "completion_tokens": sum(c["completion_tokens"] for c in self.calls),
            "usd": round(sum(c["usd"] for c in self.calls), 6),
            "seconds": round(sum(c["seconds"] for c in self.calls), 2),
            "models": sorted({c["routed_model"] for c in self.calls}),
        }
