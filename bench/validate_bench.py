"""Check every seeded bug: the visible suite passes with the bug, the hidden test fails with it,
and the hidden test passes on clean Harbor."""
import pathlib, shutil, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from bugs import BUGS

HARBOR = pathlib.Path(__file__).parent / "harbor"

def run(repo, paths):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *paths], cwd=repo, capture_output=True, text=True)
    return r.returncode == 0

ok = True
for b in BUGS:
    with tempfile.TemporaryDirectory() as d:
        repo = pathlib.Path(d) / "h"; shutil.copytree(HARBOR, repo)
        (repo / "test_hidden.py").write_text(b["test"])
        clean = run(repo, ["test_hidden.py"])
        src = (repo / b["file"]).read_text()
        assert src.count(b["find"]) == 1, (b["id"], "find not unique")
        src = src.replace(b["find"], b["replace"])
        if "find2" in b:
            src = src.replace(b["find2"], b["replace2"])
        (repo / b["file"]).write_text(src)
        vis = run(repo, ["tests"]); hid = run(repo, ["test_hidden.py"])
        good = clean and vis and not hid
        ok &= good
        print(b["id"], "OK" if good else f"BAD clean={clean} visible={vis} hidden_on_bug={hid}")
print("ALL OK" if ok else "PROBLEMS"); sys.exit(0 if ok else 1)
