#!/usr/bin/env python3
"""Demo script GarapanGuard Sprite — jalankan: python3 demo.py

Menjalankan percakapan contoh secara offline (connector jatuh ke mock lokal
kalau gateway Sprites belum ketemu; di Sprite dengan connector terpasang,
hasil cari github/web jadi hasil asli lewat gateway, tanpa Authorization).
Cocok direkam layar untuk demo Bluesky.
"""
from garapan_guard.agent import GarapanGuardAgent

SCRIPT = [
    "halo",
    "deadline",
    "ringkasan",
    "cek: Garapan testnet gratis pakai faucet, check-in harian dapat poin, leaderboard, peserta masih sedikit",
    "cek: Quest airdrop, wajib deposit 10 USDT dan KYC pakai KTP, bikin banyak akun biar poin besar",
    "cek: Testnet gratis poin harian, tapi wajib connect X dan follow akun X",
    "bikin banyak akun buat farming poin",
    "connector",
    "cari github: testnet quest tracker",
    "cari web: garapan testnet gratis poin harian",
]


def main() -> None:
    agent = GarapanGuardAgent()
    print("=" * 64)
    print("🛡️  GarapanGuard Sprite — demo")
    print("=" * 64)
    for message in SCRIPT:
        print(f"\n🧑 Bos: {message}")
        print(f"🤖 Guard: {agent.respond(message)['reply']}")
    print("\n" + "=" * 64)
    print("Demo selesai. Deadline submit Hack-mas: 2 Jan 2027 15:00 WIB.")


if __name__ == "__main__":
    main()
