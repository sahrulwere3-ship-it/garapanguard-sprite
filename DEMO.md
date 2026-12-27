# Demo & Submit — Fly.io Hack-mas 2026

**Deadline submit: 2 Jan 2027 15:00 WIB.** Syarat: personal agent jalan di
Fly Sprite + minimal 1 Sprites connector (key di luar Sprite,
`gateway_base_url` via `sprite-env connectors find`, tanpa Authorization
header) · share demo di Bluesky tag **@flydotio** · submit Google Form
berisi code + demo + description.

## Checklist sebelum rekam

- [ ] Akun Fly.io jadi, Sprite dibuat
- [ ] Connector GitHub dan/atau Tavily terpasang ke Sprite dari dashboard
      (key dimasukkan di dashboard Fly, BUKAN di Sprite/repo)
- [ ] Di dalam Sprite: `sprite-env connectors find github` mengembalikan
      `gateway_base_url`
- [ ] `python3 -m garapan_guard connector` → source `sprite-env`, live
- [ ] `PORT=8080 python3 -m garapan_guard serve` → UI kebuka di URL Sprite

## Naskah demo (±60–90 detik, rekam layar)

1. **Pembuka (UI chat di URL Sprite):** "Ini GarapanGuard, personal agent
   Bahasa Indonesia saya yang jalan di Fly Sprite. Tugasnya jaga deadline
   garapan testnet saya dan saring garapan berbahaya."
2. Ketik `deadline` → daftar urut paling dekat, waktu WIB, ikon urgensi.
3. Ketik `cek: Quest airdrop wajib deposit 10 USDT dan KYC, bikin banyak
   akun biar poin besar` → verdict `SKIP` + alasan per temuan.
4. Ketik `cek: Testnet gratis pakai faucet, check-in harian dapat poin,
   leaderboard` → verdict `GAS`.
5. **Bukti connector:** ketik `connector` → gateway_base_url dari
   `sprite-env connectors find`, lalu `cari github: testnet quest tracker`
   → hasil asli dari gateway. Narasi: "Key GitHub tidak ada di Sprite sama
   sekali — agent cuma tahu gateway_base_url dari sprite-env dan kirim
   request tanpa Authorization header. Gateway yang pegang key-nya."
6. Penutup: "Stdlib Python saja, nol dependensi, nol secret di repo."

Versi offline/CLI (kalau mau rekam terminal): `python3 demo.py` menjalankan
seluruh percakapan contoh; di Sprite hasil cari jadi asli, di lokal
ditandai mock secara jujur.

## Draft post Bluesky

> 🛡️ GarapanGuard Sprite — personal agent Bahasa Indonesia saya untuk
> @flydotio Hack-mas: jaga deadline garapan testnet (WIB), vetting
> anti-sybil/anti-deposit, dan cari info via Sprites connector GitHub/Tavily.
> Key connector tidak pernah menyentuh Sprite — agent menemukan
> gateway_base_url via `sprite-env connectors find` dan request tanpa
> Authorization header. Python stdlib saja, nol dependensi.
> [video demo] [link code]

## Isi Google Form submit

- **Code:** link repo/folder proyek ini
- **Demo:** link post Bluesky di atas (tag @flydotio)
- **Description:** GarapanGuard Sprite is an Indonesian-language personal
  agent running on a Fly Sprite. It tracks free testnet/airdrop ("garapan")
  deadlines in WIB with urgency levels, vets new opportunities against
  anti-sybil/anti-deposit guardrails (deposit/mainnet/KYC/seed-phrase/
  multi-account/IP-sharing = SKIP; mandatory X = owner's decision), and
  searches GitHub/Tavily through Sprites connectors: it discovers
  `gateway_base_url` via `sprite-env connectors find` and calls the gateway
  with no Authorization header, so API keys never touch the Sprite. Pure
  Python stdlib, zero dependencies, with a deterministic local mock fallback
  (always labeled) for offline demos and a unittest suite covering the
  guardrails, deadline logic, connector discovery, the no-Authorization
  guarantee, agent intents, and the HTTP API.
