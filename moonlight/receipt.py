"""Signed receipts. Every pull request carries a receipt: what was asked, what changed (hashes),
how it was verified (a fresh-process test rerun, exit code and output hash), what it cost, and
which models served it, signed with Ed25519. Anyone can verify a receipt against the public key
in keys/moonlight.pub; changing any field breaks the signature."""
import base64
import hashlib
import json
import os
import pathlib

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

PUBKEY_PATH = pathlib.Path(__file__).resolve().parent.parent / "keys" / "moonlight.pub"


def sha256(text):
    return hashlib.sha256(text.encode() if isinstance(text, str) else text).hexdigest()


def canonical(body):
    # Numbers in receipts are written as strings (usd, seconds) or integers, so any JSON
    # implementation (the inbox verifies in the browser) produces these exact bytes.
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _key():
    seed = os.environ.get("MOONLIGHT_SIGNING_KEY", "").strip()
    if seed:
        return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(seed)), "pinned"
    return Ed25519PrivateKey.generate(), "ephemeral"


def public_hex(private_key):
    return private_key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()


def sign(body):
    key, kind = _key()
    signed = dict(body)
    signed["signer"] = {"alg": "Ed25519", "public_key": public_hex(key), "key": kind}
    signature = key.sign(canonical(signed))
    return {"receipt": signed, "signature": base64.b64encode(signature).decode()}


def verify(envelope, trusted_public_hex=None):
    """True only if the signature matches the receipt and, when given, the trusted key."""
    receipt = envelope["receipt"]
    pub = receipt["signer"]["public_key"]
    if trusted_public_hex and pub != trusted_public_hex:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub)).verify(base64.b64decode(envelope["signature"]), canonical(receipt))
        return True
    except (InvalidSignature, ValueError):
        return False


def trusted_key():
    """The repository's published key, or MOONLIGHT_TRUSTED_KEY when set (tests, other repositories)."""
    override = os.environ.get("MOONLIGHT_TRUSTED_KEY", "").strip()
    if override:
        return override
    return PUBKEY_PATH.read_text().strip() if PUBKEY_PATH.exists() else None


def build(result, issue, base_commit=""):
    """The receipt body for a finished fix: no secrets, no prompts, only verifiable facts."""
    c = result["cost"]
    return {
        "moonlight": "receipt/v1",
        "issue": {"id": issue["id"], "title": issue["title"], "report_sha256": sha256(issue["title"] + "\n" + issue["body"])},
        "base_commit": base_commit,
        "status": result["status"],
        "change": {"files": result.get("changed", []), "diff_sha256": sha256(result.get("diff", ""))},
        "verifier": result.get("verifier", {}),
        "guard": {"passed": not result.get("blocked"), "violations": result.get("blocked", []), "canary_tripped": result.get("canary_tripped", False)},
        "cost": {"usd": f"{c['usd']:.6f}", "measured_by": "nexus usage.cost" if c.get("cost_measured") else "estimate",
                 "prompt_tokens": c["prompt_tokens"], "completion_tokens": c["completion_tokens"], "calls": c["calls"]},
        "route": {"endpoint": "Fireworks Nexus Auto", "open_weight_only": True, "served_models": c["models"]},
        "rounds": result.get("rounds"),
        "seconds": f"{result.get('seconds') or 0:.1f}",
    }
