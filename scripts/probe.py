"""One Nexus Auto call to confirm the key, the open-weight setting and what the response reports.
Prints the routed model, usage and Fireworks response headers. Never prints the key."""
import json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from moonlight.nexus import ENDPOINT, MODEL

key = os.environ.get("FIREWORKS_API_KEY")
if not key:
    print("FIREWORKS_API_KEY is not set"); sys.exit(2)
body = json.dumps({"model": MODEL, "max_tokens": 40, "messages": [{"role": "user", "content": "Reply with the single word: moonlight"}]}).encode()
req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "moonlight/0.1"})
t = time.time()
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read()); headers = dict(r.headers)
except urllib.error.HTTPError as e:
    print("HTTP", e.code, e.read()[:600].decode("utf-8", "replace")); sys.exit(1)
safe = {k: v for k, v in data.items() if k != "choices"}
safe["reply"] = data["choices"][0]["message"].get("content")
safe["seconds"] = round(time.time() - t, 2)
safe["headers"] = {k: v for k, v in headers.items() if "key" not in k.lower() and "auth" not in k.lower()}
print(json.dumps(safe, indent=1))
