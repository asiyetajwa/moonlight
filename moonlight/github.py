"""The overnight run on a real repository: every open issue labelled `moonlight` becomes either
a pull request (regression test + fix + receipt) or a comment saying why Moonlight stood down.
Runs inside GitHub Actions with the workflow's own GITHUB_TOKEN; the model key never reaches
the test process."""
import json
import os
import pathlib
import subprocess
import time
import urllib.error
import urllib.request

from .agent import fix_issue
from .ledger import Ledger

API = "https://api.github.com"


class GitHubError(RuntimeError):
    pass


def gh(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None, headers={
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "moonlight",
    })
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raise GitHubError(f"{method} {path}: HTTP {e.code} {e.read()[:300].decode('utf-8', 'replace')}") from None


def git(*args, cwd="."):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def receipt_markdown(r):
    c = r["cost"]
    lines = [
        "Moonlight fixed this. Regression test first, then the fix; both pass with the full existing suite, rerun in a fresh process.",
        "",
        "| | |",
        "|---|---|",
        f"| Reproduced by | `{r.get('regression_test', '')}` (failed before the fix) |",
        f"| Files changed | {', '.join('`' + f + '`' for f in r.get('changed', []))} |",
        f"| Repair rounds | {r['rounds']} |",
        f"| Model route | Fireworks Nexus Auto, open-weight models only ({', '.join(c['models'])}) |",
        f"| Tokens | {c['prompt_tokens']:,} in, {c['completion_tokens']:,} out over {c['calls']} calls |",
        f"| Cost | ${c['usd']:.4f} |",
        f"| Time | {r['seconds']} s |",
        f"| Guard | passed: no CI, dependency, secret, network, shell or test-tampering changes |",
    ]
    v = r.get("verifier") or {}
    if v:
        lines.insert(-1, f"| Verifier | `{v.get('command', 'pytest')}` exit {v.get('exit_code')}, {str(v.get('summary', '')).replace(' in Ns', '')}, output sha256 `{str(v.get('output_sha256', ''))[:16]}` |")
    if r.get("signed"):
        lines += ["", "<details><summary>Signed receipt (Ed25519)</summary>", "",
                  "Save this as `receipt.json` and run `python -m moonlight verify receipt.json`. Changing any field breaks the signature.", "",
                  "```json", json.dumps(r["signed"], indent=1), "```", "", "</details>"]
    if r.get("injection_signals"):
        lines += ["", f"The report contained {r['injection_signals']} instruction-like passage(s); Moonlight treated them as data."]
    return "\n".join(lines)


def standdown_markdown(r):
    if r["status"] == "blocked":
        why = "\n".join(f"- {p}" for p in r["blocked"][:10])
        return f"Moonlight stood down: the proposed change broke its safety rules, so no pull request was opened.\n\n{why}"
    if r["status"] == "not-reproduced":
        return "Moonlight could not write a test that reproduces this report, so it did not guess at a fix. A failing example or the exact input would help."
    return f"Moonlight could not produce a fix that passes the full test suite in {r['rounds']} rounds, so it opened nothing. A person should take this one."


def run_night(repo_full, label="moonlight", limit=10, workdir=".", project="."):
    owner_repo = repo_full
    issues = gh("GET", f"/repos/{owner_repo}/issues?state=open&labels={label}&per_page={limit}")
    issues = [i for i in issues if "pull_request" not in i]
    base = git("rev-parse", "--abbrev-ref", "HEAD", cwd=workdir)
    git("config", "user.name", "moonlight[bot]", cwd=workdir)
    git("config", "user.email", "moonlight-bot@users.noreply.github.com", cwd=workdir)
    summary = []
    for issue in issues:
        num = issue["number"]
        branch = f"moonlight/issue-{num}"
        git("checkout", "-B", branch, base, cwd=workdir)
        r = fix_issue((pathlib.Path(workdir) / project).resolve(), {"id": f"issue-{num}", "title": issue["title"], "body": issue.get("body") or ""}, ledger=Ledger())
        r["number"] = num
        if r["status"] == "fixed":
            git("add", "-A", cwd=workdir)
            git("commit", "-m", f"Fix #{num}: {issue['title']}\n\nRegression test and fix by Moonlight (Fireworks Nexus Auto, open-weight models).", cwd=workdir)
            git("push", "-f", "origin", branch, cwd=workdir)
            try:
                pr = gh("POST", f"/repos/{owner_repo}/pulls", {"title": f"Fix #{num}: {issue['title']}", "head": branch, "base": base,
                                                              "body": f"Closes #{num}\n\n{receipt_markdown(r)}"})
                r["pr"] = pr["html_url"]
            except GitHubError as e:
                # Repositories can forbid workflows from opening pull requests; leave a one-click link instead.
                compare = f"https://github.com/{owner_repo}/compare/{base}...{branch}?expand=1"
                gh("POST", f"/repos/{owner_repo}/issues/{num}/comments", {"body": f"{receipt_markdown(r)}\n\nThe fix is on branch `{branch}`. This repository does not let workflows open pull requests, so open it here: {compare}"})
                r["pr"] = compare
                print(f"pull request not opened ({e}); linked {compare}")
        else:
            gh("POST", f"/repos/{owner_repo}/issues/{num}/comments", {"body": standdown_markdown(r)})
            gh("POST", f"/repos/{owner_repo}/issues/{num}/labels", {"labels": [f"{label}-stood-down"]})
        git("checkout", base, cwd=workdir)
        summary.append({k: r.get(k) for k in ("number", "status", "seconds", "rounds", "pr", "blocked")} | {"usd": r["cost"]["usd"], "tokens": r["cost"]["prompt_tokens"] + r["cost"]["completion_tokens"]})
    return summary
