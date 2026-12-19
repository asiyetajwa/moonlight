"""Token and cost ledger. Cost is the exact figure Nexus reports for each call (usage.cost).
Only if a response carries no cost is it estimated from prices.json, priced at the highest
listed rate so it is never under-reported, and marked as estimated."""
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


class BudgetExceeded(RuntimeError):
    pass


class Ledger:
    """budget_usd caps one issue; Moonlight stops before a call once the cap is spent."""

    def __init__(self, budget_usd=None):
        self.calls = []
        self.budget_usd = budget_usd

    def check_budget(self):
        spent = sum(c["usd"] for c in self.calls)
        if self.budget_usd is not None and spent >= self.budget_usd:
            raise BudgetExceeded(f"spent ${spent:.4f} of ${self.budget_usd:.2f}")

    def record(self, **call):
        reported = call.get("reported_usd")
        if reported is not None:
            call["usd"] = float(reported)
            call["cost_source"] = "nexus"
        else:
            price, priced_as = price_for(call["routed_model"])
            call["usd"] = (call["prompt_tokens"] * price["input"] + call["completion_tokens"] * price["output"]) / 1e6
            call["cost_source"] = f"estimated ({priced_as})"
        self.calls.append(call)

    def totals(self):
        return {
            "calls": len(self.calls),
            "prompt_tokens": sum(c["prompt_tokens"] for c in self.calls),
            "completion_tokens": sum(c["completion_tokens"] for c in self.calls),
            "usd": round(sum(c["usd"] for c in self.calls), 6),
            "seconds": round(sum(c["seconds"] for c in self.calls), 2),
            "models": sorted({c["routed_model"] for c in self.calls}),
            "cost_measured": all(c.get("cost_source") == "nexus" for c in self.calls),
        }
