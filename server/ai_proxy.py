"""Tiny AI proxy so the API key stays on YOUR server, never inside the phone app.

  export ANTHROPIC_API_KEY=...        # your key
  export PROXY_SECRET=choose-a-long-random-string
  export AI_MODEL=claude-sonnet-5-5   # any vision-capable model you have access to
  python3 server/ai_proxy.py          # listens on :8080

POST /ask   headers: X-Proxy-Secret: <secret>
            json: {"question": "...", "image_b64": "<optional JPEG base64>"}
reply json: {"answer": "..."}
Run it behind HTTPS (e.g. a reverse proxy) before using it away from home.
"""
import json, os, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

API_URL = "https://api.anthropic.com/v1/messages"
SYSTEM = ("You are the voice assistant in a pair of smart glasses. Answer in one or two short "
          "spoken-style sentences. If an image is provided, it is what the wearer is looking at.")


def ask_model(question, image_b64=None):
    content = []
    if image_b64:
        content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": image_b64}})
    content.append({"type": "text", "text": question})
    body = {"model": os.environ.get("AI_MODEL", "claude-sonnet-5-5"), "max_tokens": 300,
            "system": SYSTEM, "messages": [{"role": "user", "content": content}]}
    req = urllib.request.Request(API_URL, data=json.dumps(body).encode(), method="POST", headers={
        "content-type": "application/json", "anthropic-version": "2023-06-01",
        "x-api-key": os.environ["ANTHROPIC_API_KEY"]})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        raw = json.dumps(obj).encode()
        self.send_response(code); self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

    def do_POST(self):
        if self.path != "/ask":
            return self._send(404, {"error": "not found"})
        if self.headers.get("X-Proxy-Secret") != os.environ.get("PROXY_SECRET", "\0"):
            return self._send(401, {"error": "unauthorized"})
        try:
            n = int(self.headers.get("content-length", 0))
            if n > 8_000_000:
                return self._send(413, {"error": "too large"})
            req = json.loads(self.rfile.read(n))
            self._send(200, {"answer": ask_model(req["question"], req.get("image_b64"))})
        except urllib.error.HTTPError as e:
            self._send(502, {"error": f"upstream {e.code}"})
        except Exception as e:
            self._send(400, {"error": type(e).__name__})


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
