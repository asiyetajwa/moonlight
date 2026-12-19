import argparse
import json
import os
import pathlib

from .agent import fix_issue
from .github import run_night
from . import receipt as receipt_mod


def _verify_envelope(envelope, trusted):
    try:
        ok = receipt_mod.verify(envelope, trusted)
    except Exception:
        ok = False
    label = None
    try:
        label = envelope["receipt"]["issue"]["id"]
    except Exception:
        label = None
    return label, bool(ok)


def verify_file(path):
    data = json.loads(pathlib.Path(path).read_text())
    trusted = receipt_mod.trusted_key()
    entries = []
    if isinstance(data, dict) and "results" in data and isinstance(data["results"], list):
        for r in data["results"]:
            if isinstance(r, dict) and r.get("signed"):
                label, ok = _verify_envelope(r["signed"], trusted)
                entries.append((label or r.get("issue") or "?", ok))
    else:
        label, ok = _verify_envelope(data, trusted)
        entries.append((label or "?", ok))
    bad = False
    for label, ok in entries:
        print(f"{label}  {'valid' if ok else 'INVALID'}")
        bad = bad or not ok
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(prog="moonlight", description="Overnight repo maintainer on Fireworks Nexus Auto (open-weight models).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("night", help="turn every open issue labelled `moonlight` into a tested PR or a stand-down note")
    n.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    n.add_argument("--label", default="moonlight")
    n.add_argument("--report", default="moonlight-night.json")
    n.add_argument("--project", default=".", help="subdirectory holding the code and its tests")
    f = sub.add_parser("fix", help="fix one report in a local working copy")
    f.add_argument("--title", required=True)
    f.add_argument("--body", required=True)
    f.add_argument("--path", default=".")
    v = sub.add_parser("verify", help="verify signed receipts in a JSON file")
    v.add_argument("file")
    a = ap.parse_args()
    if a.cmd == "night":
        summary = run_night(a.repo, label=a.label, project=a.project)
        pathlib.Path(a.report).write_text(json.dumps(summary, indent=1))
        print(json.dumps(summary, indent=1))
    elif a.cmd == "verify":
        raise SystemExit(verify_file(a.file))
    else:
        r = fix_issue(pathlib.Path(a.path).resolve(), {"id": "local", "title": a.title, "body": a.body})
        print(json.dumps({k: v for k, v in r.items() if k != "calls"}, indent=1, default=str))


if __name__ == "__main__":
    main()
