"""Fireworks Nexus client. Every model call goes to Nexus Auto (model "auto"); the account is set
to Fireworks-hosted open-weight models only. Usage is recorded for the cost ledger."""
import json
import os
import time
import urllib.error
import urllib.request

ENDPOINT = os.environ.get("NEXUS_ENDPOINT", "https://api.fireworks.ai/inference/v1/chat/completions")
MODEL = os.environ.get("NEXUS_MODEL", "auto")


class NexusError(RuntimeError):
    pass


class Nexus:
    def __init__(self, api_key=None, ledger=None, timeout=180):
        self.api_key = api_key or os.environ.get("FIREWORKS_API_KEY")
        if not self.api_key:
            raise NexusError("FIREWORKS_API_KEY is not set")
        self.ledger = ledger
        self.timeout = timeout

    def chat(self, messages, purpose, max_tokens=4000, temperature=0.2):
        if self.ledger is not None:
            self.ledger.check_budget()
        body = json.dumps({
            "model": MODEL,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }).encode()
        last = None
        for attempt in range(4):
            req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "moonlight/0.1",
            })
            started = time.time()
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read())
                    headers = dict(resp.headers)
                break
            except urllib.error.HTTPError as e:
                detail = e.read()[:400].decode("utf-8", "replace")
                last = NexusError(f"HTTP {e.code}: {detail}")
                if e.code not in (408, 429, 500, 502, 503, 504):
                    raise last
            except (urllib.error.URLError, TimeoutError) as e:
                last = NexusError(str(e))
            time.sleep(2 * (attempt + 1))
        else:
            raise last
        elapsed = time.time() - started
        usage = data.get("usage") or {}
        text = data["choices"][0]["message"].get("content") or ""
        if self.ledger is not None:
            self.ledger.record(
                purpose=purpose,
                routed_model=headers.get("X-Firerouter-Served-Model") or data.get("model", MODEL),
                reported_usd=usage.get("cost"),
                reasoning_tokens=int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) or 0),
                prompt_tokens=int(usage.get("prompt_tokens", 0)),
                completion_tokens=int(usage.get("completion_tokens", 0)),
                cached_tokens=int((usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0),
                seconds=round(elapsed, 2),
                headers={k: v for k, v in headers.items() if k.lower().startswith(("fireworks-", "x-fireworks", "x-nexus", "x-firerouter"))},
            )
        return text
