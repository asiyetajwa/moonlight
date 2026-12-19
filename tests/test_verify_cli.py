import json
import pathlib
import subprocess
import sys

from moonlight import receipt

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _run(path):
    return subprocess.run(
        [sys.executable, "-m", "moonlight", "verify", str(path)],
        cwd=ROOT, capture_output=True, text=True,
    )


def _body():
    return {"moonlight": "receipt/v1", "issue": {"id": "B01"}, "cost": {"usd": "0.012300"}}


def test_verify_valid_receipt(tmp_path):
    env = receipt.sign(_body())
    p = tmp_path / "r.json"
    p.write_text(json.dumps(env))
    r = _run(p)
    assert r.returncode == 0
    assert "B01  valid" in r.stdout


def test_verify_tampered_receipt(tmp_path):
    env = receipt.sign(_body())
    env["receipt"]["cost"]["usd"] = "0.000100"
    p = tmp_path / "r.json"
    p.write_text(json.dumps(env))
    r = _run(p)
    assert r.returncode == 1
    assert "B01  INVALID" in r.stdout


def test_verify_results_file(tmp_path):
    env = receipt.sign(_body())
    p = tmp_path / "bench.json"
    p.write_text(json.dumps({"results": [{"issue": "B01", "signed": env}]}))
    r = _run(p)
    assert r.returncode == 0
    assert "B01  valid" in r.stdout
