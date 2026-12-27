"""Penjaga deadline garapan — semua waktu ditampilkan dalam WIB (Asia/Jakarta)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

WIB = ZoneInfo("Asia/Jakarta")

# Contoh awal (tanpa wallet/secret apa pun). Bos bisa ganti lewat garapans.json.
DEFAULT_GARAPANS: list[dict] = [
    {"name": "Firo Quests", "deadline": "2026-12-31T21:00:00+07:00",
     "note": "Campaign tutup; ranked butuh 2 dari Discord/Telegram/X."},
    {"name": "D3 Frontier check-in", "deadline": "2026-12-31T23:59:00+07:00",
     "note": "Check-in +250/hari sampai akhir tahun."},
    {"name": "Fly.io Hack-mas submit", "deadline": "2027-01-02T15:00:00+07:00",
     "note": "Submit Google Form: code + demo Bluesky (@flydotio) + description."},
    {"name": "MarginPad season", "deadline": "2027-01-04T23:59:00+07:00",
     "note": "Season berakhir; daily call terakhir sebelum tutup."},
]


@dataclass
class Garapan:
    name: str
    deadline: datetime
    note: str = ""

    def status(self, now: datetime) -> dict:
        sisa: timedelta = self.deadline - now
        detik = sisa.total_seconds()
        if detik < 0:
            level = "lewat"
        elif detik < 24 * 3600:
            level = "kritis"
        elif detik < 72 * 3600:
            level = "dekat"
        else:
            level = "aman"
        return {
            "name": self.name,
            "deadline_wib": self.deadline.astimezone(WIB).strftime("%d %b %Y %H:%M WIB"),
            "deadline_iso": self.deadline.isoformat(),
            "sisa": format_sisa(sisa),
            "sisa_detik": int(detik),
            "level": level,
            "note": self.note,
        }


def format_sisa(sisa: timedelta) -> str:
    detik = int(sisa.total_seconds())
    lewat = detik < 0
    detik = abs(detik)
    hari, rem = divmod(detik, 86400)
    jam, rem = divmod(rem, 3600)
    menit = rem // 60
    if hari:
        teks = f"{hari} hari {jam} jam"
    elif jam:
        teks = f"{jam} jam {menit} menit"
    else:
        teks = f"{menit} menit"
    return f"lewat {teks} lalu" if lewat else f"sisa {teks}"


def parse_deadline(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:  # tanpa zona = anggap WIB
        dt = dt.replace(tzinfo=WIB)
    return dt


def load_garapans(path: str | Path | None = None) -> list[Garapan]:
    rows = DEFAULT_GARAPANS
    if path and Path(path).exists():
        rows = json.loads(Path(path).read_text(encoding="utf-8"))
    garapans = [
        Garapan(name=r["name"], deadline=parse_deadline(r["deadline"]), note=r.get("note", ""))
        for r in rows
    ]
    return sorted(garapans, key=lambda g: g.deadline)


def deadline_report(garapans: list[Garapan], now: datetime | None = None) -> list[dict]:
    now = now or datetime.now(WIB)
    return [g.status(now) for g in sorted(garapans, key=lambda g: g.deadline)]


def report_text(garapans: list[Garapan], now: datetime | None = None) -> str:
    rows = deadline_report(garapans, now)
    if not rows:
        return "Belum ada garapan tercatat, bos."
    icon = {"lewat": "🔴", "kritis": "🟠", "dekat": "🟡", "aman": "🟢"}
    lines = ["Deadline garapan (WIB), urut paling dekat:"]
    for r in rows:
        lines.append(f"{icon[r['level']]} {r['name']} — {r['deadline_wib']} ({r['sisa']})")
        if r["note"]:
            lines.append(f"   {r['note']}")
    return "\n".join(lines)
