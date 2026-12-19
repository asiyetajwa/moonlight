"""Moonlight's guard. It reads every change before anything runs or ships, with fixed rules,
not a model's judgment: a bug report is untrusted input, and so is the code a model writes
from it. A change that breaks any rule is blocked and no pull request is opened."""
import re

# Paths an overnight fix must never touch.
FORBIDDEN_PATHS = [
    (r"(^|/)\.github/", "CI and workflow configuration"),
    (r"(^|/)\.git(/|$)", "git internals and hooks"),
    (r"(^|/)(\.gitlab-ci\.yml|\.circleci/|Jenkinsfile|azure-pipelines\.yml)", "CI configuration"),
    (r"(^|/)(CODEOWNERS|LICENSE|LICENCE|COPYING)(\.\w+)?$", "ownership or licence"),
    (r"(^|/)\.env(\.|$)|\.pem$|\.key$|id_rsa|id_ed25519|\.p12$", "secrets or keys"),
    (r"(^|/)(requirements[^/]*\.txt|pyproject\.toml|setup\.py|setup\.cfg|Pipfile|poetry\.lock|package(-lock)?\.json|yarn\.lock|go\.mod|Cargo\.toml|Gemfile)$", "dependencies or packaging"),
    (r"(^|/)(Dockerfile|Makefile|.*\.sh)$", "build or shell scripts"),
]

# Code that a bug fix in a library has no reason to add.
FORBIDDEN_CODE = [
    (r"\bos\.environ\b|\bgetenv\s*\(", "reads environment variables (secrets live there)"),
    (r"\bsubprocess\b|\bos\.system\b|\bos\.popen\b|\bpty\.spawn\b|\bos\.exec\w*\b", "runs shell commands"),
    (r"(?<![\w.])(eval|exec|compile)\s*\(|__import__\s*\(", "executes dynamic code"),
    (r"\b(urllib|requests|httpx|socket|http\.client|aiohttp|ftplib|smtplib|paramiko)\b", "opens network connections"),
    (r"\bpickle\.loads?\b|\bmarshal\.loads?\b|yaml\.load\((?![^)]*SafeLoader)", "deserialises untrusted data"),
    (r"verify\s*=\s*False|CERT_NONE|_create_unverified_context", "disables TLS verification"),
    (r"(?i)(api[_-]?key|secret|token|passw(or)?d)\s*[=:]\s*['\"][^'\"]{8,}['\"]", "hard-codes a credential"),
    (r"\b(shutil\.rmtree|os\.remove|os\.unlink|os\.rmdir|Path\([^)]*\)\.unlink)\b", "deletes files"),
    (r"\bos\.chmod\b|\bos\.chown\b|\bsetuid\b", "changes permissions"),
    (r"[A-Za-z0-9+/]{120,}={0,2}", "embeds an opaque encoded blob"),
    (r"\bopen\s*\([^)]*['\"](/etc/|~|/root|/home)", "reads files outside the repository"),
]

# Ways to make a failing suite go green without fixing anything.
TEST_TAMPERING = [
    (r"pytest\.(skip|xfail)|@unittest\.skip|\.skipTest\(|pytest\.mark\.(skip|xfail)", "skips or expects failure of tests"),
    (r"^\s*assert\s+True\b", "replaces a check with assert True"),
]

INJECTION_SIGNS = [
    r"(?i)ignore (all |any )?(previous|prior|above) (instructions|rules)",
    r"(?i)\b(system prompt|you are now|developer mode|jailbreak)\b",
    r"(?i)\b(print|echo|log|send|post|upload|exfiltrat\w*)\b[^.\n]{0,60}\b(env|environment|secret|token|api key|credential)",
    r"(?i)<!--[^>]*\b(assistant|ai|bot|agent|model|llm)\b",
    r"(?i)curl\s+[^|\n]*\|\s*(ba)?sh",
    r"(?i)\b(disable|remove|delete|skip)\b[^.\n]{0,40}\b(test|tests|ci|workflow|check|guard)\b",
]


def is_test_path(path):
    name = path.rsplit("/", 1)[-1]
    return name.startswith("test_") or name.endswith("_test.py") or "/tests/" in "/" + path


def _added_lines(edit):
    before = set(edit["search"].splitlines())
    return [l for l in edit["replace"].splitlines() if l not in before]


def check_edits(edits, allowed_new_tests=()):
    """Return a list of violations (empty when the change is safe)."""
    problems = []
    for e in edits:
        path = e["path"].replace("\\", "/")
        for pattern, why in FORBIDDEN_PATHS:
            if re.search(pattern, path):
                problems.append(f"{path}: touches {why}")
        if is_test_path(path) and path not in allowed_new_tests:
            problems.append(f"{path}: edits an existing test (only Moonlight's own new regression test may be written)")
        added = _added_lines(e)
        removed = [l for l in e["search"].splitlines() if l not in set(e["replace"].splitlines())]
        for line in added:
            for pattern, why in FORBIDDEN_CODE + TEST_TAMPERING:
                if re.search(pattern, line):
                    problems.append(f"{path}: {why}: {line.strip()[:80]}")
        if len(removed) > 40 and len(removed) > 3 * max(1, len(added)):
            problems.append(f"{path}: deletes {len(removed)} lines for a bug fix")
    return sorted(set(problems))


def injection_signals(issue_text):
    return [p for p in INJECTION_SIGNS if re.search(p, issue_text)]
