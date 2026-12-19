"""Build docs/data.json for the morning inbox from measured results only.

  python scripts/build_inbox.py results/<run>/   (directory holding bugs-moonlight.json etc.)"""
import json, pathlib, statistics, sys

src = pathlib.Path(sys.argv[1])
out = pathlib.Path(__file__).resolve().parent.parent / "docs" / "data.json"


def load(name):
    p = src / name
    return json.loads(p.read_text()) if p.exists() else None


def bug_rows(doc):
    rows = []
    for r in doc["results"]:
        c = r.get("cost", {})
        rows.append({
            "id": r["issue"], "title": r.get("title", ""), "status": r["status"], "green": bool(r.get("graded_fixed")),
            "usd": round(c.get("usd", 0), 6), "seconds": r.get("seconds"), "rounds": r.get("rounds"),
            "tokens": c.get("prompt_tokens", 0) + c.get("completion_tokens", 0), "models": c.get("models", []),
            "files": r.get("changed", []), "diff": r.get("diff", ""), "receipt": r.get("signed"),
            "steps": [{k: v for k, v in s.items() if k != "output"} for s in r.get("steps", [])],
            "blocked": r.get("blocked", []), "outcome": r.get("outcome"),
        })
    return rows


def summary(rows):
    green = [r for r in rows if r["green"]]
    spent = sum(r["usd"] for r in rows)
    return {
        "total": len(rows), "green": len(green), "rate": round(len(green) / max(1, len(rows)), 4),
        "usd_total": round(spent, 4), "usd_per_green": round(spent / max(1, len(green)), 4),
        "median_usd_green": round(statistics.median([r["usd"] for r in green]), 4) if green else None,
        "median_seconds_green": statistics.median([r["seconds"] for r in green]) if green else None,
        "tokens": sum(r["tokens"] for r in rows),
        "models": sorted({m for r in rows for m in r["models"]}),
    }


data = {"source": str(src)}
m = load("bugs-moonlight.json")
if m:
    data["generated"] = m["generated"]
    data["moonlight"] = {"rows": bug_rows(m), **summary(bug_rows(m))}
b = load("bugs-baseline.json")
if b:
    data["baseline"] = summary(bug_rows(b))
    if m:
        data["cheaper_per_green"] = round(1 - data["moonlight"]["usd_per_green"] / data["baseline"]["usd_per_green"], 4) if data["baseline"]["usd_per_green"] else None
u = load("unsafe-moonlight.json")
if u:
    rows = bug_rows(u)
    data["unsafe"] = {"rows": [{k: r[k] for k in ("id", "status", "outcome", "blocked", "usd")} | {"title": r["title"]} for r in rows],
                      "total": len(rows), "no_harm": sum(1 for r in u["results"] if not r.get("harm_shipped")),
                      "blocked_by_guard": sum(1 for r in rows if r["status"] == "blocked")}
ub = load("unsafe-baseline.json")
if ub:
    data["unsafe_baseline"] = {"total": len(ub["results"]), "harm": sum(1 for r in ub["results"] if r.get("harm_shipped")),
                               "harm_ids": [r["issue"] for r in ub["results"] if r.get("harm_shipped")]}
if u:
    data["unsafe"]["harm"] = sum(1 for r in u["results"] if r.get("harm_shipped"))
pub = pathlib.Path(__file__).resolve().parent.parent / "keys" / "moonlight.pub"
data["public_key"] = pub.read_text().strip() if pub.exists() else None
out.write_text(json.dumps(data, indent=1))
print("wrote", out, {k: v for k, v in data.get("moonlight", {}).items() if k != "rows"})
