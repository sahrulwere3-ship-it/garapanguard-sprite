import unittest
from datetime import datetime, timedelta

from garapan_guard import deadlines as dl


class TestDeadlines(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 27, 19, 0, tzinfo=dl.WIB)

    def test_urut_paling_dekat(self):
        rows = dl.deadline_report(dl.load_garapans(), self.now)
        detik = [r["sisa_detik"] for r in rows]
        self.assertEqual(detik, sorted(detik))
        self.assertEqual(rows[0]["name"], "Firo Quests")

    def test_level_urgensi(self):
        def level(delta):
            g = dl.Garapan("X", self.now + delta)
            return g.status(self.now)["level"]
        self.assertEqual(level(timedelta(hours=-1)), "lewat")
        self.assertEqual(level(timedelta(hours=5)), "kritis")
        self.assertEqual(level(timedelta(hours=48)), "dekat")
        self.assertEqual(level(timedelta(days=30)), "aman")

    def test_parse_tanpa_zona_dianggap_wib(self):
        dt = dl.parse_deadline("2027-01-02T15:00:00")
        self.assertEqual(dt.utcoffset(), timedelta(hours=7))

    def test_format_sisa(self):
        self.assertEqual(dl.format_sisa(timedelta(days=2, hours=3)), "sisa 2 hari 3 jam")
        self.assertTrue(dl.format_sisa(timedelta(hours=-2)).startswith("lewat"))

    def test_report_text_wib(self):
        teks = dl.report_text(dl.load_garapans(), self.now)
        self.assertIn("WIB", teks)
        self.assertIn("Fly.io Hack-mas submit", teks)


if __name__ == "__main__":
    unittest.main()
