import unittest
import logic
import storage

RATES = {"USD_KRW": 1400.0, "BDT_USD": 120.0}
ROW = {"id": "T1", "rent": 300000, "deposit": 0, "minutes": 5}


class ScoreTests(unittest.TestCase):
    def test_perfect_room(self):
        self.assertEqual(logic.score_listing(ROW, 500000, 1000000)["total"], 100)

    def test_too_expensive_far_room(self):
        row = {"id": "T2", "rent": 700000, "deposit": 3000000, "minutes": 60}
        self.assertEqual(logic.score_listing(row, 500000, 1000000)["total"], 0)

    def test_middle(self):
        row = {"id": "T3", "rent": 500000, "deposit": 1000000, "minutes": 25}
        s = logic.score_listing(row, 500000, 1000000)
        self.assertEqual((s["afford"], s["deposit"], s["prox"]), (33, 100, 50))
        self.assertIn(s["total"], (57, 58))

    def test_rank_orders_by_score_then_sort(self):
        rows = [dict(ROW, id="A", rent=480000), dict(ROW, id="B", rent=300000)]
        self.assertEqual(logic.rank_listings(rows)[0]["id"], "B")
        self.assertEqual(logic.rank_listings(rows, "rent_desc")[0]["id"], "A")
        with self.assertRaises(ValueError):
            logic.rank_listings(rows, "nope")


class ParseTests(unittest.TestCase):
    good = {"name": "Test Stay", "area": "Hwayang-dong", "rent": "400,000", "deposit": "0", "minutes": "8"}

    def test_good_row_fills_defaults(self):
        row = logic.parse_listing(self.good)
        self.assertEqual(row["university"], "Konkuk")
        self.assertEqual(row["rent"], 400000)
        self.assertEqual(row["room_type"], "Standard")

    def test_bad_rows(self):
        for patch in ({"name": "x"}, {"rent": "50"}, {"rent": "abc"}, {"area": "Mars"},
                      {"minutes": "0"}, {"deposit": "-1"}, {"room_type": "Castle"}):
            with self.assertRaises(ValueError, msg=str(patch)):
                logic.parse_listing(dict(self.good, **patch))

    def test_filters(self):
        f = logic.parse_filters({"max_rent": "400000", "bangla": "1", "sort": "rent_asc"})
        self.assertEqual(f, {"max_rent": 400000, "bangla": 1, "sort": "rent_asc"})
        with self.assertRaises(ValueError):
            logic.parse_filters({"max_minutes": "500"})

    def test_filter_listings(self):
        rows = [dict(ROW, id="A", area="Hongdae", university="Hongik", bangla=0, meals=0, utilities=0,
                     room_type="Standard", gender="Male only"),
                dict(ROW, id="B", area="Hongdae", university="Hongik", bangla=1, meals=0, utilities=0,
                     room_type="Standard", gender="Any")]
        self.assertEqual([r["id"] for r in logic.filter_listings(rows, {"bangla": 1})], ["B"])
        self.assertEqual([r["id"] for r in logic.filter_listings(rows, {"gender": "Female only"})], ["B"])


class MoneyTests(unittest.TestCase):
    def test_conversion(self):
        self.assertAlmostEqual(logic.convert_amount(1400, "KRW", "USD", RATES), 1.0)
        self.assertAlmostEqual(logic.convert_amount(120, "BDT", "USD", RATES), 1.0)
        self.assertAlmostEqual(logic.convert_amount(1, "USD", "KRW", RATES), 1400)

    def test_bad_conversion(self):
        with self.assertRaises(ValueError):
            logic.convert_amount(-1, "KRW", "USD", RATES)
        with self.assertRaises(ValueError):
            logic.convert_amount(1, "EUR", "USD", RATES)

    def test_move_in(self):
        self.assertEqual(logic.move_in_cost({"rent": 400000, "deposit": 100000})["total"], 500000)


class LeaseTests(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(logic.lease_risk(100, 0, 1000)["level"], "SAFE")
        self.assertEqual(logic.lease_risk(600, 0, 1000)["level"], "MODERATE")
        self.assertEqual(logic.lease_risk(750, 0, 1000)["level"], "MODERATE")
        self.assertEqual(logic.lease_risk(751, 0, 1000)["level"], "HIGH")

    def test_errors(self):
        with self.assertRaises(ValueError):
            logic.lease_risk(1, 1, 0)
        with self.assertRaises(ValueError):
            logic.lease_risk(-1, 1, 10)

    def test_gauge_angle(self):
        self.assertEqual([logic.gauge_angle(p) for p in (0, 50, 100, 150)], [-90, 0, 90, 90])


class RunwayTests(unittest.TestCase):
    def test_runs_out(self):
        r = logic.runway(1_000_000, 500_000, 0, 0, 0, 300_000, 200_000)
        self.assertEqual(r["start"], 500_000)
        self.assertEqual(r["broke_month"], 2)
        self.assertEqual(r["rows"][0]["balance"], 0)

    def test_work_income(self):
        r = logic.runway(0, 0, 0, 10, 10000, 0, 0)
        self.assertEqual(r["income"], round(10 * 10000 * 52 / 12))

    def test_errors(self):
        with self.assertRaises(ValueError):
            logic.runway(-1, 0, 0, 0, 0, 0, 0)
        with self.assertRaises(ValueError):
            logic.runway(0, 0, 0, 80, 1, 0, 0)


class SeedTests(unittest.TestCase):
    def test_seed_loads_into_schema(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "t.db")
            storage.init_db(db)
            rows = storage.load_listings(db)
            self.assertGreaterEqual(len(rows), 15)
            self.assertEqual(len({r["id"] for r in rows}), len(rows))


if __name__ == "__main__":
    unittest.main()
