# 🛡️ GarapanGuard Sprite

Personal agent Bahasa Indonesia yang berjalan di **Fly Sprite** untuk menjaga
"garapan" (testnet/airdrop hunting gratis) milik bos Sahrul Were:

- **Jaga deadline** — daftar garapan urut paling dekat, semua waktu WIB,
  level urgensi 🔴 lewat / 🟠 kritis (<24 jam) / 🟡 dekat (<72 jam) / 🟢 aman.
- **Vetting anti-sybil / anti-deposit** — deskripsi garapan baru dinilai
  terhadap guardrails: deposit/mainnet/KYC/seed phrase/multi-akun/berbagi IP
  = `SKIP`; wajib X/Telegram = `BUTUH_KEPUTUSAN_BOS` (agent tidak menyentuh
  X); testnet gratis + poin harian = `GAS`.
- **Cari info via Sprites connector** — GitHub & Tavily lewat gateway
  Sprites. **API key tidak pernah ada di Sprite**: agent menemukan
  `gateway_base_url` dengan `sprite-env connectors find <nama>` dan mengirim
  request **tanpa header Authorization** (gateway yang menyuntikkan
  kredensial di luar Sprite). Client secara eksplisit membuang header
  Authorization kalau ada kode yang mencoba menyelipkannya — ada test-nya.

Python 3.11+ **stdlib saja**, nol dependensi, nol secret di repo.

## Cara connector bekerja

```python
from garapan_guard.connectors import ConnectorService

svc = ConnectorService()
svc.status()                 # gateway tiap connector (atau mock lokal)
svc.search("github", "testnet quest tracker")
svc.search("tavily", "garapan testnet gratis")
```

Di balik layar (`garapan_guard/connectors.py`):

1. `discover("github")` menjalankan `sprite-env connectors find github`
   dan mem-parse `gateway_base_url` dari output (JSON murni, JSON bersarang,
   atau baris `gateway_base_url: https://...` — semua ditangani).
2. `ConnectorClient` memanggil gateway (`GET /search/repositories` untuk
   GitHub, `POST /search` untuk Tavily) dengan header `Accept`/`User-Agent`
   saja — **tidak ada Authorization**.
3. Kalau `sprite-env` tidak ada / gateway tidak ketemu (mis. demo lokal),
   service jatuh ke **mock lokal deterministik** dan hasilnya selalu
   ditandai `"mock": true` — demo tetap jalan offline, tidak pernah
   menyamar jadi hasil asli. Gateway error pun dilaporkan jujur di field
   `reason`, bukan diam-diam diganti.

Override dev lokal (opsional): `GARAPANGUARD_CONNECTOR_GITHUB_URL=http://localhost:9999`.
Di Sprite, jalur normalnya selalu `sprite-env connectors find`.

## Jalan lokal (tanpa Sprite)

```bash
python3 demo.py                                   # demo percakapan offline
python3 -m garapan_guard deadlines                # daftar deadline (WIB)
python3 -m garapan_guard ringkasan
python3 -m garapan_guard cek "testnet gratis, check-in harian, poin, tapi wajib deposit"
python3 -m garapan_guard cari github "quest tracker"
python3 -m garapan_guard cari web "airdrop testnet gratis"
python3 -m garapan_guard serve --port 8080        # UI chat di http://localhost:8080
python3 -m unittest discover -s tests -v          # tests
```

Data garapan: salin `garapans.example.json` → `garapans.json`, edit isinya,
lalu `python3 -m garapan_guard --garapans garapans.json deadlines`.
Format: `[{"name": "...", "deadline": "2027-01-02T15:00:00+07:00", "note": "..."}]`
(deadline tanpa zona waktu dianggap WIB). Jangan taruh wallet/seed/secret
apa pun di file ini.

API HTTP: `GET /health`, `GET /api/deadlines`, `GET /api/summary`,
`GET /api/connectors`, `POST /api/chat {"message": "..."}`,
`POST /api/vet {"text": "..."}`.

## Setup di Fly Sprite

Prasyarat: akun Fly.io + Sprite yang sudah dibuat, dan minimal **satu
Sprites connector terpasang** ke Sprite itu (GitHub dan/atau Tavily) dari
dashboard Fly — di situlah key disimpan, di luar Sprite.

```bash
# 1. Masuk ke Sprite, ambil kode proyek ini (git clone / salin folder)
cd garapanguard-sprite        # folder proyek ini

# 2. Verifikasi connector ketemu dari dalam Sprite (key TIDAK ditampilkan)
sprite-env connectors find github
sprite-env connectors find tavily

# 3. Cek status dari sisi agent
python3 -m garapan_guard connector
#    -> gateway_base_url terisi + source "sprite-env" = connector asli jalan

# 4. Jalankan agent (PORT mengikuti environment Sprite/Fly bila ada)
PORT=8080 python3 -m garapan_guard serve
```

Lalu buka URL publik Sprite: UI chat siap dipakai. Coba `deadline`,
`cek: ...`, dan `cari github: ...` — pencarian terakhir membuktikan
connector jalan end-to-end tanpa key di Sprite dan tanpa Authorization header.

## Struktur

```
garapan_guard/
  agent.py       intent routing Bahasa Indonesia
  guardrails.py  vetting anti-sybil/anti-deposit + penolakan keras
  deadlines.py   penjaga deadline WIB + urgensi
  connectors.py  sprite-env discovery + gateway client (tanpa Authorization) + mock
  server.py      HTTP server stdlib + UI chat
  cli.py         CLI
demo.py          script demo (offline-safe)
tests/           unittest: guardrails, deadlines, connectors, agent, server
DEMO.md          naskah demo Bluesky + checklist submit Hack-mas
```

## Guardrails (aturan bos, dikodifikasi)

Gratis/testnet saja · satu akun satu wallet (anti-sybil) · seed/private key
tidak pernah diminta/ditampilkan · tanpa KYC · tanpa berbagi IP/bandwidth ·
X/Telegram hanya bos yang sentuh, agent cukup kasih link/draft dan verdict
`BUTUH_KEPUTUSAN_BOS`.
