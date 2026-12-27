"""HTTP server stdlib saja (http.server) — cukup untuk demo di Sprite.

Endpoint:
  GET  /                halaman chat sederhana
  GET  /health          {"ok": true}
  GET  /api/deadlines   daftar deadline JSON
  GET  /api/summary     ringkasan JSON
  GET  /api/connectors  status gateway connector
  POST /api/chat        {"message": "..."} -> {intent, reply, data}
  POST /api/vet         {"text": "..."}    -> hasil vetting
"""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import deadlines as dl
from .agent import GarapanGuardAgent
from .guardrails import vet

_INDEX_HTML = """<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GarapanGuard Sprite</title>
<style>body{font-family:system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem}
pre{white-space:pre-wrap;background:#111;color:#eee;padding:1rem;border-radius:8px;min-height:200px}
input{width:75%;padding:.6rem}button{padding:.6rem 1rem}</style></head>
<body><h1>🛡️ GarapanGuard Sprite</h1>
<p>Personal agent Bahasa Indonesia: jaga deadline garapan, vetting anti-sybil/anti-deposit,
cari info via Sprites connector (key tidak pernah ada di Sprite).</p>
<pre id="out">Ketik "deadline", "ringkasan", "cek: ...", "cari github: ...", atau "cari web: ..."</pre>
<input id="msg" placeholder="Perintah untuk agent..." autofocus>
<button onclick="send()">Kirim</button>
<script>
async function send(){
  const msg=document.getElementById('msg').value;
  const out=document.getElementById('out');
  out.textContent='...';
  const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({message:msg})});
  const d=await r.json();
  out.textContent=d.reply;
}
document.getElementById('msg').addEventListener('keydown',e=>{if(e.key==='Enter')send()});
</script></body></html>"""


def make_handler(agent: GarapanGuardAgent):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # diamkan log bawaan
            pass

        def _json(self, obj, status=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                body = _INDEX_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/health":
                self._json({"ok": True, "agent": "GarapanGuard Sprite"})
            elif self.path == "/api/deadlines":
                self._json(dl.deadline_report(agent.garapans, agent.now_fn()))
            elif self.path == "/api/summary":
                self._json(agent.respond("ringkasan"))
            elif self.path == "/api/connectors":
                self._json(agent.connectors.status())
            else:
                self._json({"error": "tidak ditemukan"}, 404)

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8") or "{}")
            except (json.JSONDecodeError, UnicodeDecodeError):
                return self._json({"error": "JSON tidak valid"}, 400)
            if self.path == "/api/chat":
                self._json(agent.respond(str(payload.get("message", ""))))
            elif self.path == "/api/vet":
                self._json(vet(str(payload.get("text", ""))).to_dict())
            else:
                self._json({"error": "tidak ditemukan"}, 404)

    return Handler


def serve(agent: GarapanGuardAgent | None = None, host: str = "0.0.0.0",
          port: int | None = None) -> ThreadingHTTPServer:
    port = port if port is not None else int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer((host, port), make_handler(agent or GarapanGuardAgent()))
    print(f"GarapanGuard Sprite jalan di http://{host}:{port} (Ctrl+C untuk berhenti)")
    return server


if __name__ == "__main__":
    serve().serve_forever()
