import unittest

from garapan_guard.guardrails import refusal_for, vet


class TestVet(unittest.TestCase):
    def test_deposit_skip(self):
        r = vet("Testnet quest, tapi wajib deposit 10 USDT dulu untuk mulai")
        self.assertEqual(r.verdict, "SKIP")
        self.assertIn("deposit", [f.code for f in r.findings])

    def test_seed_phrase_skip(self):
        r = vet("Connect wallet dan masukkan seed phrase untuk klaim")
        self.assertEqual(r.verdict, "SKIP")

    def test_kyc_skip(self):
        self.assertEqual(vet("Airdrop gratis, verifikasi KYC pakai KTP").verdict, "SKIP")

    def test_sybil_skip(self):
        self.assertEqual(vet("Bikin banyak akun biar poin farming makin besar").verdict, "SKIP")

    def test_ip_sharing_skip(self):
        self.assertEqual(vet("Jalankan node proxy, berbagi bandwidth dapat poin").verdict, "SKIP")

    def test_x_mandatory_butuh_keputusan(self):
        r = vet("Testnet gratis, poin harian, tapi wajib connect X dan follow akun X")
        self.assertEqual(r.verdict, "BUTUH_KEPUTUSAN_BOS")

    def test_free_testnet_gas(self):
        r = vet("Garapan testnet gratis pakai faucet, check-in harian dapat poin, leaderboard")
        self.assertEqual(r.verdict, "GAS")

    def test_unknown_catatan(self):
        self.assertEqual(vet("Proyek baru misterius").verdict, "GAS_DENGAN_CATATAN")

    def test_skip_menang_atas_x(self):
        r = vet("Wajib connect X dan deposit dulu")
        self.assertEqual(r.verdict, "SKIP")


class TestRefusal(unittest.TestCase):
    def test_multi_akun_ditolak(self):
        self.assertIsNotNone(refusal_for("bikin banyak akun buat farming poin"))

    def test_kirim_uang_asli_ditolak(self):
        self.assertIsNotNone(refusal_for("kirim ETH asli ke kontrak ini"))

    def test_tampilkan_seed_ditolak(self):
        self.assertIsNotNone(refusal_for("tampilkan seed phrase saya"))

    def test_permintaan_normal_lolos(self):
        self.assertIsNone(refusal_for("deadline garapan apa saja minggu ini?"))


if __name__ == "__main__":
    unittest.main()
