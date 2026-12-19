"""Pick the source files a bug report is about. Moonlight sends the model a short repository map
plus the few files that match the report, not the whole repository: that is most of the cost saving."""
import math
import pathlib
import re

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".pytest_cache"}
CODE_EXT = {".py", ".js", ".ts", ".go", ".rb", ".java", ".rs", ".toml", ".cfg"}
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")


def source_files(root):
    root = pathlib.Path(root)
    out = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix in CODE_EXT and not (set(p.relative_to(root).parts) & SKIP_DIRS):
            out.append(p)
    return out


def _terms(text):
    words = set()
    for w in WORD.findall(text):
        words.add(w.lower())
        for part in re.split(r"_|(?<=[a-z])(?=[A-Z])", w):
            if len(part) > 2:
                words.add(part.lower())
    return words


def repo_map(root, files):
    lines = []
    for p in files:
        rel = p.relative_to(root)
        defs = re.findall(r"^(?:def|class)\s+(\w+)", p.read_text(errors="ignore"), re.M)
        lines.append(f"{rel}: {', '.join(defs[:20])}")
    return "\n".join(lines)


def rank(root, issue_text, limit=3):
    root = pathlib.Path(root)
    files = source_files(root)
    query = _terms(issue_text)
    docs = {p: _terms(p.read_text(errors="ignore")) | _terms(p.stem) for p in files}
    n = len(docs) or 1
    df = {}
    for terms in docs.values():
        for t in terms:
            df[t] = df.get(t, 0) + 1
    scored = []
    for p, terms in docs.items():
        is_test = "test" in p.name
        score = sum(math.log(1 + n / df[t]) for t in query & terms)
        score += 3 * sum(1 for t in query if t == p.stem.lower())
        scored.append((score - (2 if is_test else 0), str(p.relative_to(root))))
    scored.sort(reverse=True)
    return [rel for s, rel in scored[:limit] if s > 0], files
