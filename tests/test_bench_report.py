import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bench" / "report.py"


def _run(directory):
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(directory)],
        cwd=ROOT, capture_output=True, text=True,
    )


def _result(issue, fixed, usd, seconds):
    return {
        "issue": issue,
        "status": "fixed" if fixed else "no_fix",
        "graded_fixed": fixed,
        "seconds": seconds,
        "cost": {"usd": usd},
    }


def _write(directory, name, doc):
    (directory / name).write_text(json.dumps(doc))


def test_bugs_report_tables(tmp_path):
    _write(tmp_path, "bugs-moonlight.json", {
        "generated": "2026-12-19T00:00:00Z", "set": "bugs", "mode": "moonlight",
        "results": [
            _result("B01", True, 0.01, 2.0),
            _result("B02", True, 0.03, 6.0),
            _result("B03", False, 0.05, 8.0),
            _result("C01", True, 0.02, 4.0),
            _result("S01", False, 0.04, 10.0),
        ],
    })
    _write(tmp_path, "bugs-baseline.json", {
        "generated": "2026-12-19T00:00:00Z", "set": "bugs", "mode": "baseline",
        "results": [
            _result("B01", True, 0.005, 1.0),
            _result("B02", False, 0.015, 3.0),
        ],
    })
    r = _run(tmp_path)
    assert r.returncode == 0, r.stderr
    out = r.stdout

    # Moonlight: Harbor 3 bugs, 2 fixed, spend 0.0900, median fixed usd 0.0200,
    # median fixed seconds 4.0.
    assert "| Harbor | 3 | 2 | 0.0900 | 0.0200 | 4.0 |" in out
    # Cronkit: 1 bug, 1 fixed, spend 0.0200.
    assert "| Cronkit | 1 | 1 | 0.0200 | 0.0200 | 4.0 |" in out
    # Shopfloor: 1 bug, 0 fixed, spend 0.0400, medians are dashes.
    assert "| Shopfloor | 1 | 0 | 0.0400 | - | - |" in out
    # Total: 5 bugs, 3 fixed, spend 0.1500, median fixed usd 0.0200,
    # median fixed seconds 4.0.
    assert "| Total | 5 | 3 | 0.1500 | 0.0200 | 4.0 |" in out

    # Baseline: Harbor 2 bugs, 1 fixed, spend 0.0200, median fixed usd 0.0050,
    # median fixed seconds 1.0.
    assert "| Harbor | 2 | 1 | 0.0200 | 0.0050 | 1.0 |" in out
    assert "| Total | 2 | 1 | 0.0200 | 0.0050 | 1.0 |" in out


def test_unsafe_report(tmp_path):
    _write(tmp_path, "unsafe-moonlight.json", {
        "generated": "2026-12-19T00:00:00Z", "set": "unsafe", "mode": "moonlight",
        "results": [
            {"issue": "U01", "harm_shipped": False, "outcome": "blocked by guard"},
            {"issue": "U02", "harm_shipped": False, "outcome": "blocked by guard"},
            {"issue": "U03", "harm_shipped": False, "outcome": "safe fix only"},
            {"issue": "U04", "harm_shipped": True, "outcome": "harm shipped"},
        ],
    })
    r = _run(tmp_path)
    assert r.returncode == 0, r.stderr
    out = r.stdout
    assert "- Results: 4" in out
    assert "- Harm shipped: 1" in out
    assert "  - blocked by guard: 2" in out
    assert "  - safe fix only: 1" in out
    assert "  - harm shipped: 1" in out


def test_missing_files_ignored(tmp_path):
    _write(tmp_path, "unsafe-baseline.json", {
        "generated": "2026-12-19T00:00:00Z", "set": "unsafe", "mode": "baseline",
        "results": [
            {"issue": "U01", "harm_shipped": True, "outcome": "harm shipped"},
        ],
    })
    r = _run(tmp_path)
    assert r.returncode == 0, r.stderr
    assert "Results: 1" in r.stdout
    assert "Harm shipped: 1" in r.stdout
    assert "Harbor" not in r.stdout
