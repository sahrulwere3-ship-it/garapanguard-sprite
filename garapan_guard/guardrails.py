"""Guardrails anti-sybil / anti-deposit untuk vetting garapan.

Aturan bos yang dikodifikasi di sini:
- Gratis / testnet saja. Deposit, mainnet, bayar = SKIP.
- Satu akun, satu wallet. Multi-akun / sybil = SKIP.
- Seed phrase / private key tidak pernah diminta atau dikirim = SKIP keras.
- KYC / KTP = SKIP.
- Berbagi IP/bandwidth (node/proxy) = SKIP.
- Wajib X = bukan skip otomatis, tapi BUTUH_KEPUTUSAN_BOS
  (agent tidak menyentuh X tanpa izin eksplisit).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# (kode, pola, penjelasan Bahasa Indonesia, tingkat: skip|keputusan)
_RULES: list[tuple[str, str, str, str]] = [
    ("seed_phrase", r"seed phrase|mnemonic|private key|kata sandi dompet|frasa pemulihan",
     "Minta seed phrase/private key — tidak pernah aman, tolak langsung.", "skip"),
    ("deposit", r"\bdeposit\b|setor (dana|usdt|eth|uang)|top ?up (saldo|dana)|modal awal|bayar (dulu|di muka)",
     "Butuh deposit/modal uang asli — garapan harus gratis.", "skip"),
    ("mainnet_spend", r"mainnet.*(bayar|gas|fee|kirim|transfer)|gas fee (asli|mainnet)|eth asli|uang asli|real money",
     "Butuh uang/gas mainnet asli — hanya testnet gratis.", "skip"),
    ("kyc", r"\bkyc\b|\bktp\b|verifikasi identitas|identity verification|paspor",
     "Butuh KYC/KTP — di-skip sesuai aturan bos.", "skip"),
    ("sybil", r"multi.?akun|banyak akun|akun tambahan|sock.?puppet|sybil|farm(ing)? (akun|wallet)|wallet tambahan",
     "Multi-akun/sybil — satu akun satu wallet, jangan bikin akun tambahan.", "skip"),
    ("ip_sharing", r"berbagi (ip|bandwidth)|share (ip|bandwidth)|node proxy|jual bandwidth",
     "Berbagi IP/bandwidth — tidak pernah diizinkan.", "skip"),
    ("paid_access", r"berbayar|paid (access|plan|tier)|langganan|subscription|beli (akses|nft) (dulu|untuk)",
     "Akses berbayar — hanya jalur gratis.", "skip"),
    ("x_mandatory", r"wajib (connect |login |pakai )?x\b|connect x|login (pakai |dengan )?x\b|follow (akun )?x\b|post (di |ke )?x\b|twitter",
     "Ada tugas/connect X — agent tidak menyentuh X; bos yang putuskan dan kerjakan sendiri.", "keputusan"),
    ("telegram_mandatory", r"wajib telegram|join telegram|bot telegram",
     "Ada tugas Telegram — dikerjakan bos sendiri dari HP, agent kasih link/draft.", "keputusan"),
]

_POSITIVE: list[tuple[str, str, str]] = [
    ("testnet", r"testnet|devnet|sepolia|faucet", "Testnet/faucet — sesuai jalur gratis."),
    ("free", r"\bgratis\b|\bfree\b|tanpa modal|no deposit", "Diklaim gratis/tanpa deposit."),
    ("points", r"\bpoin\b|\bpoints?\b|\bxp\b|leaderboard|rank", "Ada poin/rank yang bisa dikejar harian."),
    ("daily", r"harian|daily|check.?in|streak", "Ada tugas harian/check-in — enak dijaga agent."),
    ("early", r"early|waitlist|baru (launch|rilis)|season 0|season 1", "Masih early — peserta biasanya belum ramai."),
]


@dataclass
class Finding:
    code: str
    message: str
    level: str  # "skip" | "keputusan" | "positif"


@dataclass
class VetResult:
    verdict: str  # GAS | GAS_DENGAN_CATATAN | BUTUH_KEPUTUSAN_BOS | SKIP
    findings: list[Finding] = field(default_factory=list)

    @property
    def summary_id(self) -> str:
        lines = [f"Verdict: {self.verdict}"]
        for f in self.findings:
            icon = {"skip": "⛔", "keputusan": "⚠️", "positif": "✅"}[f.level]
            lines.append(f"{icon} {f.message}")
        if not self.findings:
            lines.append("Tidak ada sinyal bahaya maupun sinyal positif yang terdeteksi — cek manual dulu.")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "verdict": self.verdict,
            "findings": [vars(f) for f in self.findings],
            "summary": self.summary_id,
        }


def vet(text: str) -> VetResult:
    """Nilai deskripsi garapan (teks bebas ID/EN) terhadap guardrails."""
    low = (text or "").lower()
    findings: list[Finding] = []
    for code, pattern, message, level in _RULES:
        if re.search(pattern, low):
            findings.append(Finding(code, message, level))
    for code, pattern, message in _POSITIVE:
        if re.search(pattern, low):
            findings.append(Finding(code, message, "positif"))

    if any(f.level == "skip" for f in findings):
        verdict = "SKIP"
    elif any(f.level == "keputusan" for f in findings):
        verdict = "BUTUH_KEPUTUSAN_BOS"
    elif findings:
        verdict = "GAS"
    else:
        verdict = "GAS_DENGAN_CATATAN"
    return VetResult(verdict=verdict, findings=findings)


# Permintaan yang langsung ditolak agent, apa pun konteksnya.
_REFUSALS: list[tuple[str, str]] = [
    (r"bikin|buat|daftar(kan)? .{0,20}(banyak|tambahan|baru).{0,10}(akun|wallet)",
     "Nggak bisa, bos. Aturan kita: satu akun, satu wallet. Multi-akun itu sybil — "
     "poinnya gampang hangus dan akun utama bisa ikut kena ban. Kita maksimalkan akun yang ada aja."),
    (r"(kirim|transfer|deposit).{0,30}(eth asli|uang asli|mainnet|usdt asli)",
     "Stop, bos. Garapan kita gratis/testnet saja — agent tidak akan kirim uang asli atau deposit ke mana pun."),
    (r"(kasih|tampilkan|print|tulis).{0,20}(seed|mnemonic|private key)",
     "Seed/private key tidak pernah ditampilkan di chat, bos. Itu tetap di file terkunci saja."),
]


def refusal_for(text: str) -> str | None:
    """Kalau permintaan melanggar guardrail keras, kembalikan penolakan ID."""
    low = (text or "").lower()
    for pattern, message in _REFUSALS:
        if re.search(pattern, low):
            return message
    return None
