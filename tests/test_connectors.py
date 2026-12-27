import json
import subprocess
import unittest

from garapan_guard.connectors import (
    ConnectorClient,
    ConnectorEndpoint,
    ConnectorService,
    discover,
    parse_discovery_output,
)


def fake_runner(stdout, returncode=0):
    def run(cmd, **kwargs):
        assert cmd[:3] == ["sprite-env", "connectors", "find"], cmd
        return subprocess.CompletedProcess(cmd, returncode, stdout=stdout, stderr="")
    return run


class TestParseDiscovery(unittest.TestCase):
    def test_json_gateway_base_url(self):
        out = json.dumps({"name": "github", "gateway_base_url": "https://gw.example/github/"})
        self.assertEqual(parse_discovery_output(out), "https://gw.example/github")

    def test_json_bersarang(self):
        out = json.dumps({"connector": {"gateway_base_url": "https://gw.example/tavily"}})
        self.assertEqual(parse_discovery_output(out), "https://gw.example/tavily")

    def test_teks_baris(self):
        out = "name: tavily\ngateway_base_url: https://gw.example/tavily\nstatus: ready"
        self.assertEqual(parse_discovery_output(out), "https://gw.example/tavily")

    def test_setup_url_bukan_gateway(self):
        # Output nyata sprite-env saat connector belum terpasang.
        out = json.dumps({"candidates": [], "connector": {
            "provider": "github",
            "setup_url": "https://fly.io/dashboard/org/sprites/connectors/new?type=github",
            "website_url": None}, "match": "available"})
        self.assertIsNone(parse_discovery_output(out))

    def test_kosong(self):
        self.assertIsNone(parse_discovery_output(""))
        self.assertIsNone(parse_discovery_output("tidak ada apa-apa"))


class TestDiscover(unittest.TestCase):
    def test_via_sprite_env(self):
        runner = fake_runner(json.dumps({"gateway_base_url": "https://gw.example/github"}))
        ep = discover("github", runner=runner, env={})
        self.assertEqual(ep.gateway_base_url, "https://gw.example/github")
        self.assertEqual(ep.source, "sprite-env")

    def test_sprite_env_tidak_ada(self):
        def run(cmd, **kwargs):
            raise FileNotFoundError("sprite-env")
        self.assertIsNone(discover("github", runner=run, env={}))

    def test_returncode_gagal(self):
        self.assertIsNone(discover("tavily", runner=fake_runner("", 1), env={}))

    def test_env_override_dev(self):
        ep = discover("github", runner=fake_runner(""), env={
            "GARAPANGUARD_CONNECTOR_GITHUB_URL": "http://localhost:9999/"})
        self.assertEqual(ep.gateway_base_url, "http://localhost:9999")
        self.assertEqual(ep.source, "env")


class TestClientNoAuthorization(unittest.TestCase):
    def test_tidak_pernah_kirim_authorization(self):
        seen = {}

        def transport(method, url, headers, body):
            seen.update(method=method, url=url, headers=headers, body=body)
            return 200, json.dumps({"items": [
                {"full_name": "a/b", "html_url": "https://github.com/a/b",
                 "description": "demo"}]})

        ep = ConnectorEndpoint("github", "https://gw.example/github", "sprite-env")
        client = ConnectorClient(ep, transport=transport)
        # Bahkan kalau pemanggil mencoba menyelipkan Authorization, harus dibuang.
        client.request("GET", "/search/repositories?q=x",
                       extra_headers={"Authorization": "Bearer RAHASIA"})
        self.assertNotIn("authorization", {k.lower() for k in seen["headers"]})
        self.assertNotIn("RAHASIA", json.dumps(seen["headers"]))

    def test_search_github_normalisasi(self):
        def transport(method, url, headers, body):
            self.assertIn("/search/repositories?q=garapan", url)
            return 200, json.dumps({"items": [
                {"full_name": "a/b", "html_url": "https://github.com/a/b",
                 "description": "demo"}]})
        ep = ConnectorEndpoint("github", "https://gw.example/github", "sprite-env")
        data = ConnectorClient(ep, transport=transport).search("garapan")
        self.assertFalse(data["mock"])
        self.assertEqual(data["results"][0]["title"], "a/b")

    def test_search_tavily_post(self):
        def transport(method, url, headers, body):
            self.assertEqual(method, "POST")
            self.assertEqual(json.loads(body)["query"], "airdrop testnet")
            return 200, json.dumps({"results": [
                {"title": "T", "url": "https://example.com", "content": "isi"}]})
        ep = ConnectorEndpoint("tavily", "https://gw.example/tavily", "sprite-env")
        data = ConnectorClient(ep, transport=transport).search("airdrop testnet")
        self.assertEqual(data["results"][0]["url"], "https://example.com")


class TestServiceFallback(unittest.TestCase):
    def test_mock_saat_gateway_tidak_ketemu(self):
        svc = ConnectorService(discover_fn=lambda name: None)
        data = svc.search("github", "garapan")
        self.assertTrue(data["mock"])
        self.assertTrue(data["results"])

    def test_mock_saat_gateway_error_tapi_jujur(self):
        ep = ConnectorEndpoint("tavily", "https://gw.example/tavily", "sprite-env")

        def transport(method, url, headers, body):
            return 503, "gateway down"

        svc = ConnectorService(discover_fn=lambda name: ep, transport=transport)
        data = svc.search("tavily", "x")
        self.assertTrue(data["mock"])
        self.assertIn("503", data["reason"])

    def test_status_mock(self):
        svc = ConnectorService(discover_fn=lambda name: None)
        status = svc.status()
        self.assertEqual({s["connector"] for s in status}, {"github", "tavily"})
        self.assertTrue(all(not s["live"] for s in status))


if __name__ == "__main__":
    unittest.main()
