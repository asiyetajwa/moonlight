"""Parse and apply search/replace edit blocks. The model never writes whole files and never
runs commands: it proposes exact text replacements, and Moonlight applies only blocks whose
search text appears exactly once."""
import pathlib
import re

BLOCK = re.compile(
    r"FILE:\s*(?P<path>[^\n]+)\n<<<<<<< SEARCH\n(?P<search>.*?)\n?=======\n(?P<replace>.*?)\n?>>>>>>> REPLACE",
    re.S,
)


class EditError(ValueError):
    pass


def parse(text):
    edits = []
    for m in BLOCK.finditer(text):
        path = m["path"].strip().strip("`").strip()
        edits.append({"path": path, "search": m["search"], "replace": m["replace"]})
    if not edits:
        raise EditError("no edit blocks found")
    return edits


def safe_path(root, rel):
    root = pathlib.Path(root).resolve()
    target = (root / rel).resolve()
    if root not in target.parents and target != root:
        raise EditError(f"path escapes the repository: {rel}")
    return target


def apply(root, edits):
    """Apply edits atomically: either every block applies or nothing is written."""
    staged = {}
    for e in edits:
        target = safe_path(root, e["path"])
        current = staged.get(target)
        if current is None:
            current = target.read_text() if target.exists() else None
        if e["search"].strip() == "":
            if current not in (None, ""):
                raise EditError(f"{e['path']}: empty SEARCH is only allowed for a new file")
            staged[target] = e["replace"].rstrip("\n") + "\n"
            continue
        if current is None:
            raise EditError(f"{e['path']}: file does not exist")
        count = current.count(e["search"])
        if count != 1:
            hint = "not found" if count == 0 else f"found {count} times"
            raise EditError(f"{e['path']}: SEARCH text {hint}; copy it exactly from the file")
        staged[target] = current.replace(e["search"], e["replace"], 1)
    for target, text in staged.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    return sorted(str(t.relative_to(pathlib.Path(root).resolve())) for t in staged)
