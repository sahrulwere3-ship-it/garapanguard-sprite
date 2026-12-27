"""GarapanGuard — personal agent Bahasa Indonesia untuk bos Sahrul Were.

Tugasnya sempit dan jelas: jaga deadline garapan, vetting garapan baru
terhadap guardrails anti-sybil/anti-deposit, dan cari info lewat Sprites
connector (GitHub/Tavily) tanpa key pernah menyentuh Sprite.
"""
from __future__ import annotations

import re
from datetime import datetime

from . import deadlines as dl
from .connectors import ConnectorService
from .guardrails import refusal_for, vet

HELP = """Siap, bos. Perintah yang saya bisa:
• "deadline" — daftar deadline garapan urut paling dekat (WIB)
• "ringkasan" — ringkasan: yang kritis/dekat + status connector
• "cek: <deskripsi garapan>" — vetting anti-sybil/anti-deposit
• "cari github: <kata kunci>" — cari repo via Sprites connector GitHub
• "cari web: <kata kunci>" — cari web via Sprites connector Tavily
• "connector" — status gateway connector (sprite-env / mock lokal)
Aturan tetap: gratis/testnet saja, satu akun satu wallet, X hanya bos yang sentuh."""


class GarapanGuardAgent:
    def __init__(self, garapans=None, connector_service: ConnectorService | None = None,
                 now_fn=None):
        self.garapans = garapans if garapans is not None else dl.load_garapans()
        self.connectors = connector_service or ConnectorService()
        self.now_fn = now_fn or (lambda: datetime.now(dl.WIB))

    # -- intent handlers -------------------------------------------------
    def _deadlines(self) -> dict:
        rows = dl.deadline_report(self.garapans, self.now_fn())
        return {"intent": "deadline", "reply": dl.report_text(self.garapans, self.now_fn()),
                "data": rows}

    def _summary(self) -> dict:
        rows = dl.deadline_report(self.garapans, self.now_fn())
        kritis = [r for r in rows if r["level"] in ("kritis", "lewat")]
        dekat = [r for r in rows if r["level"] == "dekat"]
        status = self.connectors.status()
        lines = [f"Ringkasan garapan, bos: {len(rows)} tercatat."]
        if kritis:
            lines.append("🔴/🟠 Perlu perhatian sekarang: " +
                         ", ".join(f"{r['name']} ({r['sisa']})" for r in kritis))
        if dekat:
            lines.append("🟡 Dekat (<72 jam): " +
                         ", ".join(f"{r['name']} ({r['sisa']})" for r in dekat))
        if not kritis and not dekat:
            lines.append("🟢 Tidak ada deadline kritis/dekat. Aman.")
        for s in status:
            mode = f"gateway {s['gateway_base_url']}" if s["live"] else "mock lokal (demo)"
            lines.append(f"🔌 Connector {s['connector']}: {mode}")
        return {"intent": "ringkasan", "reply": "\n".join(lines),
                "data": {"deadlines": rows, "connectors": status}}

    def _vet(self, text: str) -> dict:
        result = vet(text)
        return {"intent": "cek", "reply": result.summary_id, "data": result.to_dict()}

    def _search(self, connector: str, query: str) -> dict:
        data = self.connectors.search(connector, query)
        label = " (mock lokal — gateway belum ketemu)" if data["mock"] else ""
        lines = [f"Hasil {connector} untuk \"{query}\"{label}:"]
        for r in data["results"]:
            lines.append(f"• {r['title']} — {r['url']}")
            if r.get("snippet"):
                lines.append(f"  {r['snippet']}")
        if not data["results"]:
            lines.append("(tidak ada hasil)")
        return {"intent": f"cari_{connector}", "reply": "\n".join(lines), "data": data}

    def _connector_status(self) -> dict:
        status = self.connectors.status()
        lines = ["Status Sprites connector (key tinggal di gateway, bukan di Sprite):"]
        for s in status:
            if s["live"]:
                lines.append(f"🔌 {s['connector']}: gateway {s['gateway_base_url']} "
                             f"(sumber: {s['source']}, tanpa Authorization header)")
            else:
                lines.append(f"🔌 {s['connector']}: belum ketemu via sprite-env — "
                             "pakai mock lokal untuk demo")
        return {"intent": "connector", "reply": "\n".join(lines), "data": status}

    # -- main entry --------------------------------------------------------
    def respond(self, message: str) -> dict:
        text = (message or "").strip()
        low = text.lower()
        if not text:
            return {"intent": "bantuan", "reply": HELP, "data": None}

        # "cek: ..." selalu vetting dulu — deskripsi garapan jahat harus dapat
        # verdict SKIP + alasan, bukan penolakan permintaan.
        m = re.match(r"(?:cek|vetting|nilai)\s*[:\-]\s*(.+)", low, re.DOTALL)
        if m:
            return self._vet(text[m.start(1):].strip())

        refusal = refusal_for(text)
        if refusal:
            return {"intent": "ditolak_guardrail", "reply": refusal, "data": None}

        m = re.match(r"(?:cari\s+)?(github|web|tavily)\s*[:\-]\s*(.+)", low)
        if m:
            connector = "github" if m.group(1) == "github" else "tavily"
            return self._search(connector, text[m.start(2):].strip())
        if "deadline" in low or "tenggat" in low:
            return self._deadlines()
        if "ringkasan" in low or "summary" in low or "status garapan" in low:
            return self._summary()
        if "connector" in low or "gateway" in low:
            return self._connector_status()
        if any(w in low for w in ("bantuan", "help", "bisa apa", "halo", "hai")):
            return {"intent": "bantuan", "reply": HELP, "data": None}
        # Teks bebas panjang = anggap deskripsi garapan untuk di-vet.
        if len(text) > 60:
            return self._vet(text)
        return {"intent": "bantuan",
                "reply": "Belum paham, bos.\n\n" + HELP, "data": None}
