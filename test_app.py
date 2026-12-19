import os
import tempfile
import unittest

import app as app_module
import storage


class AppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "t.db")
        self.client = app_module.create_app(self.db).test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_pages_open(self):
        for url in ("/", "/find", "/goshiwon/G001", "/calculator", "/lease-check", "/add", "/about", "/health"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_unknown_room_is_404(self):
        self.assertEqual(self.client.get("/goshiwon/NOPE").status_code, 404)
        self.assertEqual(self.client.get("/nothing-here").status_code, 404)

    def test_find_filters(self):
        data = self.client.get("/api/goshiwon?area=Hwayang-dong&max_rent=400000&sort=rent_asc").get_json()
        self.assertTrue(data["count"] >= 2)
        rents = [r["rent"] for r in data["results"]]
        self.assertEqual(rents, sorted(rents))
        self.assertTrue(all(r["area"] == "Hwayang-dong" and r["rent"] <= 400000 for r in data["results"]))

    def test_bad_filter_is_400(self):
        self.assertEqual(self.client.get("/find?max_rent=abc").status_code, 400)
        self.assertEqual(self.client.get("/api/goshiwon?sort=zzz").status_code, 400)

    def test_convert_api(self):
        ok = self.client.get("/api/convert?amount=1400&from=KRW&to=USD").get_json()
        self.assertEqual(ok["value"], 1.0)
        self.assertEqual(self.client.get("/api/convert?amount=-5").status_code, 400)
        self.assertEqual(self.client.get("/api/convert?amount=x").status_code, 400)

    def test_lease_api_and_page(self):
        self.assertEqual(self.client.get("/api/lease-risk?debt=900&deposit=0&value=1000").get_json()["level"], "HIGH")
        self.assertEqual(self.client.get("/api/lease-risk?value=0").status_code, 400)
        page = self.client.get("/lease-check?run=1&debt=100&deposit=0&value=1000")
        self.assertIn(b"SAFE", page.data)

    def test_runway_page(self):
        page = self.client.get("/calculator?run=1&savings=1000000&deposit=0&rent=400000&living=300000&allowance=0&hours=0&wage=0")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"runs out in month", page.data)
        self.assertEqual(self.client.get("/calculator?run=1&savings=abc").status_code, 400)

    def test_add_room_saves_and_redirects(self):
        form = {"name": "My New Room", "area": "Hongdae", "rent": "420000", "deposit": "50000", "minutes": "9"}
        resp = self.client.post("/add", data=form)
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp.headers["Location"].endswith("/goshiwon/C001"))
        self.assertIn(b"My New Room", self.client.get("/goshiwon/C001").data)

    def test_bad_add_saves_nothing(self):
        before = len(storage.load_listings(self.db))
        resp = self.client.post("/add", data={"name": "X", "area": "Hongdae", "rent": "420000", "deposit": "0", "minutes": "9"})
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(len(storage.load_listings(self.db)), before)

    def test_html_is_escaped(self):
        form = {"name": "<script>alert(1)</script>", "area": "Hongdae", "rent": "420000", "deposit": "0", "minutes": "9"}
        self.client.post("/add", data=form)
        page = self.client.get("/goshiwon/C001").data
        self.assertNotIn(b"<script>alert(1)</script>", page)
        self.assertIn(b"&lt;script&gt;", page)

    def test_rates_update(self):
        self.assertEqual(self.client.post("/rates", data={"USD_KRW": "1450", "BDT_USD": "121"}).status_code, 302)
        self.assertEqual(storage.get_rates(self.db)["USD_KRW"], 1450.0)
        self.assertEqual(self.client.post("/rates", data={"USD_KRW": "5", "BDT_USD": "121"}).status_code, 400)

    def test_restart_keeps_data(self):
        self.client.post("/add", data={"name": "Keep Me", "area": "Sinchon", "rent": "450000", "deposit": "0", "minutes": "7"})
        again = app_module.create_app(self.db).test_client()
        self.assertEqual(again.get("/goshiwon/C001").status_code, 200)


if __name__ == "__main__":
    unittest.main()
