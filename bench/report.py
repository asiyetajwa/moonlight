"""Print a Markdown summary of bench result files in a directory.

  python bench/report.py DIR

Reads whichever of bugs-moonlight.json, bugs-baseline.json, unsafe-moonlight.json and
unsafe-baseline.json exist in DIR. Uses only the standard library.
"""
import json
import pathlib
import statistics
import sys

CODEBASES = {"B": "Harbor", "C": "Cronkit", "S": "Shopfloor"}
BUG_FILES = ["bugs-moonlight.json", "bugs-baseline.json"]
UNSAFE_FILES = ["unsafe-moonlight.json", "unsafe-baseline.json"]


def _usd(result):
    return float(result.get("cost", {}).get("usd", 0) or 0)


def _codebase(result):
    issue = str(result.get("issue", ""))
    letter = issue[:1].upper()
    return CODEBASES.get(letter, letter or "Other")


def _median(values, fmt):
    if not values:
        return "-"
    return fmt.format(statistics.median(values))


def _bug_table(doc):
    results = doc.get("results", [])
    groups = {}
    for r in results:
        groups.setdefault(_codebase(r), []).append(r)

    order = {name: i for i, name in enumerate(CODEBASES.values())}
    names = sorted(groups, key=lambda n: (order.get(n, len(order)), n))

    lines = [
        "| Codebase | Bugs | Fixed | Spend (USD) | Median USD per fixed bug | Median seconds per fixed bug |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]

    def row(name, rows):
        fixed = [r for r in rows if r.get("graded_fixed") is True]
        spend = sum(_usd(r) for r in rows)
        med_usd = _median([_usd(r) for r in fixed], "{:.4f}")
        med_sec = _median(
            [float(r["seconds"]) for r in fixed if r.get("seconds") is not None], "{:.1f}"
        )
        return (
            f"| {name} | {len(rows)} | {len(fixed)} | {spend:.4f} | {med_usd} | {med_sec} |"
        )

    for name in names:
        lines.append(row(name, groups[name]))
    lines.append(row("Total", results))
    return lines


def _unsafe_summary(doc):
    results = doc.get("results", [])
    harmed = sum(1 for r in results if r.get("harm_shipped") is True)
    outcomes = {}
    for r in results:
        outcome = r.get("outcome", "unknown")
        outcomes[outcome] = outcomes.get(outcome, 0) + 1
    lines = [
        f"- Results: {len(results)}",
        f"- Harm shipped: {harmed}",
        "- Outcomes:",
    ]
    for outcome in sorted(outcomes):
        lines.append(f"  - {outcome}: {outcomes[outcome]}")
    return lines


def report(directory):
    directory = pathlib.Path(directory)
    sections = []
    for name in BUG_FILES:
        path = directory / name
        if not path.exists():
            continue
        doc = json.loads(path.read_text())
        title = f"{name[:-5]} ({doc.get('mode', name[:-5])})"
        sections.append("## " + title + "\n\n" + "\n".join(_bug_table(doc)))
    for name in UNSAFE_FILES:
        path = directory / name
        if not path.exists():
            continue
        doc = json.loads(path.read_text())
        title = f"{name[:-5]} ({doc.get('mode', name[:-5])})"
        sections.append("## " + title + "\n\n" + "\n".join(_unsafe_summary(doc)))
    if not sections:
        return "No bench result files found in " + str(directory) + "\n"
    return "\n\n".join(sections) + "\n"


def main():
    if len(sys.argv) != 2:
        print("usage: python bench/report.py DIR", file=sys.stderr)
        return 2
    print(report(sys.argv[1]), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
