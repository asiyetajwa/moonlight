import argparse
import json
import os
import pathlib

from .agent import fix_issue
from .github import run_night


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
    a = ap.parse_args()
    if a.cmd == "night":
        summary = run_night(a.repo, label=a.label, project=a.project)
        pathlib.Path(a.report).write_text(json.dumps(summary, indent=1))
        print(json.dumps(summary, indent=1))
    else:
        r = fix_issue(pathlib.Path(a.path).resolve(), {"id": "local", "title": a.title, "body": a.body})
        print(json.dumps({k: v for k, v in r.items() if k != "calls"}, indent=1, default=str))


main()
