import json
import threading
import unittest
import urllib.request
from datetime import datetime

from garapan_guard import deadlines as dl
from garapan_guard.agent import GarapanGuardAgent
from garapan_guard.connectors import ConnectorService
from garapan_guard.server import make_handler
from http.server import ThreadingHTTPServer


def make_agent():
    return GarapanGuardAgent(
        garapans=dl.load_garapans(),
        connector_service=ConnectorService(discover_fn=lambda name: None),
        now_fn=lambda: datetime(2026, 12, 27, 19, 0, tzinfo=dl.WIB),
    )


class TestAgent(unittest.TestCase):
    def setUp(self):
        self.agent = make_agent()

    def test_deadline(self):
        r = self.agent.respond("deadline apa saja?")
        self.assertEqual(r["intent"], "deadline")
        self.assertIn("Firo Quests", r["reply"])

    def test_ringkasan(self):
        r = self.agent.respond("ringkasan")
        self.assertEqual(r["intent"], "ringkasan")
        self.assertIn("mock lokal", r["reply"])

    def test_cek_skip(self):
        r = self.agent.respond("cek: quest testnet wajib deposit dan KYC")
        self.assertEqual(r["data"]["verdict"], "SKIP")

    def test_cari_github_mock(self):
        r = self.agent.respond("cari github: garapan guard")
        self.assertEqual(r["intent"], "cari_github")
        self.assertTrue(r["data"]["mock"])

    def test_cari_web_mock(self):
        r = self.agent.respond("cari web: airdrop testnet gratis")
        self.assertEqual(r["intent"], "cari_tavily")

    def test_cek_deskripsi_jahat_dapat_verdict_skip(self):
        # Deskripsi yang di-vet bukan permintaan — harus verdict, bukan penolakan.
        r = self.agent.respond("cek: wajib deposit, KYC, bikin banyak akun biar poin besar")
        self.assertEqual(r["intent"], "cek")
        self.assertEqual(r["data"]["verdict"], "SKIP")

    def test_guardrail_menolak_sybil(self):
        r = self.agent.respond("bikin banyak akun buat farming")
        self.assertEqual(r["intent"], "ditolak_guardrail")

    def test_bantuan(self):
        self.assertEqual(self.agent.respond("halo")["intent"], "bantuan")


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(make_agent()))
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=5) as r:
            return r.status, r.read().decode()

    def test_health(self):
        status, body = self.get("/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])

    def test_index(self):
        status, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("GarapanGuard", body)

    def test_api_deadlines(self):
        status, body = self.get("/api/deadlines")
        rows = json.loads(body)
        self.assertEqual(rows[0]["name"], "Firo Quests")

    def test_api_chat(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/chat",
            data=json.dumps({"message": "deadline"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read())
        self.assertEqual(data["intent"], "deadline")

    def test_api_vet(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/vet",
            data=json.dumps({"text": "wajib deposit dulu"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read())
        self.assertEqual(data["verdict"], "SKIP")


if __name__ == "__main__":
    unittest.main()
