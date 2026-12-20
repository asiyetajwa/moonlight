import json
import os
import pathlib
import subprocess
import sys

from moonlight import receipt

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEST_SEED = "11" * 32
OTHER_SEED = "22" * 32


def _public(seed):
    os.environ["MOONLIGHT_SIGNING_KEY"] = seed
    return receipt.public_hex(receipt._key()[0])


def _run(path, trusted_seed=TEST_SEED):
    env = {**os.environ, "MOONLIGHT_TRUSTED_KEY": _public(trusted_seed)}
    return subprocess.run(
        [sys.executable, "-m", "moonlight", "verify", str(path)],
        cwd=ROOT, capture_output=True, text=True, env=env,
    )


def _sign(body, seed=TEST_SEED):
    old = os.environ.get("MOONLIGHT_SIGNING_KEY")
    os.environ["MOONLIGHT_SIGNING_KEY"] = seed
    try:
        return receipt.sign(body)
    finally:
        if old is None:
            os.environ.pop("MOONLIGHT_SIGNING_KEY", None)
        else:
            os.environ["MOONLIGHT_SIGNING_KEY"] = old


def _body():
    return {"moonlight": "receipt/v1", "issue": {"id": "B01"}, "cost": {"usd": "0.012300"}}


def test_verify_valid_receipt(tmp_path):
    env = _sign(_body())
    p = tmp_path / "r.json"
    p.write_text(json.dumps(env))
    r = _run(p)
    assert r.returncode == 0
    assert "B01  valid" in r.stdout


def test_verify_tampered_receipt(tmp_path):
    env = _sign(_body())
    env["receipt"]["cost"]["usd"] = "0.000100"
    p = tmp_path / "r.json"
    p.write_text(json.dumps(env))
    r = _run(p)
    assert r.returncode == 1
    assert "B01  INVALID" in r.stdout


def test_verify_results_file(tmp_path):
    env = _sign(_body())
    p = tmp_path / "bench.json"
    p.write_text(json.dumps({"results": [{"issue": "B01", "signed": env}]}))
    r = _run(p)
    assert r.returncode == 0
    assert "B01  valid" in r.stdout


def test_verify_rejects_other_signer(tmp_path):
    env = _sign(_body(), seed=OTHER_SEED)
    p = tmp_path / "r.json"
    p.write_text(json.dumps(env))
    r = _run(p)
    assert r.returncode == 1
    assert "B01  INVALID" in r.stdout
