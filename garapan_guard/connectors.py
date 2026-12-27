"""Sprites connector client.

Cara kerja (sesuai syarat Fly.io Hack-mas):
- Agent berjalan di Fly Sprite. API key connector TIDAK pernah ada di Sprite —
  key dipegang gateway Sprites di luar Sprite.
- Agent menemukan alamat gateway dengan menjalankan:
      sprite-env connectors find <nama>          (mis. github, tavily)
  lalu membaca `gateway_base_url` dari outputnya.
- Request ke gateway dikirim TANPA header Authorization. Gateway yang
  menyuntikkan kredensial di sisi luar. Client ini secara eksplisit menolak
  mengirim Authorization header, apa pun yang diminta pemanggil.
- Kalau `sprite-env` tidak ada (mis. demo lokal di laptop), client jatuh ke
  mock lokal yang deterministik supaya demo tetap jalan offline. Hasil mock
  selalu ditandai `mock: true` — tidak pernah menyamar jadi hasil asli.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Callable

KNOWN_CONNECTORS = ("github", "tavily")

_URL_RE = re.compile(r"https?://[^\s\"',}\]]+")
_GATEWAY_RE = re.compile(
    r"gateway_base_url[\"']?\s*[:=]\s*[\"']?(https?://[^\s\"',}\]]+)", re.IGNORECASE
)


@dataclass
class ConnectorEndpoint:
    name: str
    gateway_base_url: str
    source: str  # "sprite-env" | "env" | "mock"


def _find_gateway_in_obj(obj) -> str | None:
    if isinstance(obj, dict):
        # Hanya gateway_base_url asli. setup_url/website_url pada output
        # "available" (connector belum terpasang) BUKAN gateway.
        for key in ("gateway_base_url", "gatewayBaseUrl"):
            val = obj.get(key)
            if isinstance(val, str) and val.startswith(("http://", "https://")):
                return val.rstrip("/")
        for val in obj.values():
            found = _find_gateway_in_obj(val)
            if found:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _find_gateway_in_obj(item)
            if found:
                return found
    return None


def parse_discovery_output(text: str) -> str | None:
    """Ambil gateway_base_url dari output `sprite-env connectors find`.

    Tahan banting terhadap format: JSON murni, JSON bersarang, baris
    `gateway_base_url: https://...`, atau URL polos.
    """
    if not text:
        return None
    try:
        found = _find_gateway_in_obj(json.loads(text))
        if found:
            return found
    except (json.JSONDecodeError, ValueError):
        pass
    m = _GATEWAY_RE.search(text)
    if m:
        return m.group(1).rstrip("/")
    # URL polos (setup_url dll) bukan bukti connector terpasang.
    return None


def discover(
    name: str,
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
    env: dict | None = None,
) -> ConnectorEndpoint | None:
    """Cari gateway connector. None kalau tidak ketemu (caller pakai mock)."""
    env = os.environ if env is None else env
    # Override eksplisit untuk dev lokal; di Sprite jalur normalnya sprite-env.
    override = env.get(f"GARAPANGUARD_CONNECTOR_{name.upper()}_URL")
    if override:
        return ConnectorEndpoint(name, override.rstrip("/"), "env")
    try:
        proc = runner(
            ["sprite-env", "connectors", "find", name],
            capture_output=True, text=True, timeout=15,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return None
    if proc.returncode != 0:
        return None
    url = parse_discovery_output(proc.stdout or "")
    if not url:
        return None
    return ConnectorEndpoint(name, url, "sprite-env")


def _urllib_transport(method: str, url: str, headers: dict, body: bytes | None) -> tuple[int, str]:
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - URL dari gateway Sprites
        return resp.status, resp.read().decode("utf-8", "replace")


class ConnectorClient:
    """HTTP client ke gateway connector. Tidak pernah mengirim Authorization."""

    def __init__(self, endpoint: ConnectorEndpoint, transport=None):
        self.endpoint = endpoint
        self.transport = transport or _urllib_transport

    def request(self, method: str, path: str, payload: dict | None = None,
                extra_headers: dict | None = None) -> dict:
        url = self.endpoint.gateway_base_url + path
        headers = {
            "Accept": "application/json",
            "User-Agent": "GarapanGuard-Sprite/0.1",
        }
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode("utf-8")
        for key, val in (extra_headers or {}).items():
            if key.lower() == "authorization":
                # Key tinggal di gateway, bukan di Sprite. Tolak diam-diam
                # supaya tidak ada jalur kode yang bisa membocorkan kredensial.
                continue
            headers[key] = val
        assert not any(k.lower() == "authorization" for k in headers)
        status, text = self.transport(method, url, headers, body)
        if status >= 400:
            raise RuntimeError(f"gateway {self.endpoint.name} balas HTTP {status}: {text[:200]}")
        try:
            return json.loads(text)
        except (json.JSONDecodeError, ValueError):
            return {"raw": text}

    def search(self, query: str) -> dict:
        """Pencarian per connector: GitHub = repo search, Tavily = web search."""
        if self.endpoint.name == "github":
            q = urllib.parse.quote(query)
            data = self.request("GET", f"/search/repositories?q={q}&per_page=5")
            items = data.get("items", []) if isinstance(data, dict) else []
            results = [
                {"title": it.get("full_name", ""), "url": it.get("html_url", ""),
                 "snippet": it.get("description") or ""}
                for it in items[:5]
            ]
        elif self.endpoint.name == "tavily":
            data = self.request("POST", "/search", {"query": query, "max_results": 5})
            items = data.get("results", []) if isinstance(data, dict) else []
            results = [
                {"title": it.get("title", ""), "url": it.get("url", ""),
                 "snippet": it.get("content", "")[:200]}
                for it in items[:5]
            ]
        else:
            data = self.request("POST", "/search", {"query": query})
            results = data.get("results", []) if isinstance(data, dict) else []
        return {
            "connector": self.endpoint.name,
            "gateway_base_url": self.endpoint.gateway_base_url,
            "source": self.endpoint.source,
            "mock": False,
            "query": query,
            "results": results,
        }


_MOCK_RESULTS: dict[str, list[dict]] = {
    "github": [
        {"title": "contoh/garapan-guard", "url": "https://github.com/contoh/garapan-guard",
         "snippet": "[mock lokal] Repo contoh untuk demo offline."},
        {"title": "contoh/testnet-quest-tracker", "url": "https://github.com/contoh/testnet-quest-tracker",
         "snippet": "[mock lokal] Pelacak quest testnet harian."},
    ],
    "tavily": [
        {"title": "[mock lokal] Hasil web contoh", "url": "https://example.com/garapan",
         "snippet": "[mock lokal] Jalankan di Sprite dengan connector asli untuk hasil nyata."},
    ],
}


def mock_search(name: str, query: str, reason: str = "") -> dict:
    return {
        "connector": name,
        "gateway_base_url": None,
        "source": "mock",
        "mock": True,
        "degraded": True,
        "reason": reason or "sprite-env connectors find tidak menemukan gateway",
        "query": query,
        "results": _MOCK_RESULTS.get(name, _MOCK_RESULTS["tavily"]),
    }


class ConnectorService:
    """Pintu masuk agent: discover -> gateway asli, atau mock lokal untuk demo."""

    def __init__(self, discover_fn=discover, transport=None, fallback_to_mock: bool = True):
        self.discover_fn = discover_fn
        self.transport = transport
        self.fallback_to_mock = fallback_to_mock

    def search(self, name: str, query: str) -> dict:
        endpoint = self.discover_fn(name)
        if endpoint is None:
            if self.fallback_to_mock:
                return mock_search(name, query)
            raise RuntimeError(f"connector {name} tidak ditemukan via sprite-env")
        try:
            return ConnectorClient(endpoint, transport=self.transport).search(query)
        except Exception as exc:  # gateway error -> demo tetap jalan, tapi jujur
            if self.fallback_to_mock:
                return mock_search(name, query, reason=f"gateway error: {exc}")
            raise

    def status(self) -> list[dict]:
        out = []
        for name in KNOWN_CONNECTORS:
            ep = self.discover_fn(name)
            out.append({
                "connector": name,
                "gateway_base_url": ep.gateway_base_url if ep else None,
                "source": ep.source if ep else "mock (fallback lokal)",
                "live": ep is not None,
            })
        return out
