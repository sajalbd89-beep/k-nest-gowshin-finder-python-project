"""Database tests: constraints, transactions, concurrency, rollback, optimistic locking."""
import os
import sqlite3
import tempfile
import threading
import unittest

import logic
import storage

GOOD = {"name": "Test Rooms", "area": "Hwayang-dong", "station": "Konkuk Univ.", "rent": 400000,
        "deposit": 1000000, "minutes": 10, "room_type": "Standard", "gender": "Any", "bangla": 0,
        "meals": 0, "utilities": 0, "min_stay": 1, "note": "", "img": 1}


class DbCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "t.db")
        storage.init_db(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def count(self):
        return len(storage.load_listings(self.db))


class ConstraintTests(DbCase):
    def raw_insert(self, **over):
        row = dict(GOOD, id="X001", source="community", **over)
        with storage.open_db(self.db) as c:
            c.execute(f"INSERT INTO listings ({','.join(storage.COLUMNS)}) VALUES "
                      f"({','.join('?' * len(storage.COLUMNS))})", [row[k] for k in storage.COLUMNS])

    def test_check_rent_range(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.raw_insert(rent=5)

    def test_check_room_type(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.raw_insert(room_type="Palace")

    def test_foreign_key_area(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.raw_insert(area="Nowhere")

    def test_primary_key_unique(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with storage.open_db(self.db) as c:
                c.execute("INSERT INTO listings SELECT * FROM listings WHERE id='G001'")

    def test_rate_check(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with storage.open_db(self.db) as c:
                c.execute("UPDATE rates SET value = 5 WHERE pair = 'USD_KRW'")


class TransactionTests(DbCase):
    def test_insert_assigns_next_id(self):
        self.assertEqual(storage.insert_listing(self.db, dict(GOOD)), "C001")
        self.assertEqual(storage.insert_listing(self.db, dict(GOOD)), "C002")

    def test_concurrent_inserts_unique_ids(self):
        before, n = self.count(), 20
        ids, errors = [], []

        def work():
            try:
                ids.append(storage.insert_listing(self.db, dict(GOOD)))
            except Exception as err:       # pragma: no cover
                errors.append(err)

        threads = [threading.Thread(target=work) for _ in range(n)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(errors, [])
        self.assertEqual(len(set(ids)), n)
        self.assertEqual(self.count(), before + n)

    def test_rollback_on_error_inside_transaction(self):
        before = self.count()
        with self.assertRaises(RuntimeError):
            with storage.open_db(self.db) as c:
                with storage.transaction(c):
                    c.execute("DELETE FROM listings WHERE id = 'G001'")
                    raise RuntimeError("boom")
        self.assertEqual(self.count(), before)

    def test_rollback_on_keyboard_interrupt(self):
        before = self.count()
        with self.assertRaises(KeyboardInterrupt):
            with storage.open_db(self.db) as c:
                with storage.transaction(c):
                    c.execute("DELETE FROM listings")
                    raise KeyboardInterrupt
        self.assertEqual(self.count(), before)

    def test_failed_insert_leaves_nothing(self):
        before = self.count()
        with self.assertRaises(ValueError):
            storage.insert_listing(self.db, dict(GOOD, rent=5))
        self.assertEqual(self.count(), before)

    def test_two_rates_all_or_nothing(self):
        v = storage.get_rates(self.db)["_versions"]
        with self.assertRaises(ValueError):
            storage.set_rates(self.db, {"USD_KRW": (1450.0, v["USD_KRW"]), "BDT_USD": (5.0, v["BDT_USD"])})
        self.assertEqual(storage.get_rates(self.db)["USD_KRW"], 1400.0)

    def test_lost_update_prevented(self):
        v = storage.get_rates(self.db)["_versions"]["USD_KRW"]
        storage.set_rates(self.db, {"USD_KRW": (1450.0, v)})           # first user wins
        with self.assertRaises(storage.ConflictError):                  # second user has old version
            storage.set_rates(self.db, {"USD_KRW": (1500.0, v)})
        self.assertEqual(storage.get_rates(self.db)["USD_KRW"], 1450.0)

    def test_busy_writer_raises_busy_error(self):
        holder = storage.connect(self.db)
        holder.execute("BEGIN IMMEDIATE")
        old = storage.BUSY_TIMEOUT
        try:
            storage.BUSY_TIMEOUT = 0.1
            with self.assertRaises(storage.BusyError):
                storage.insert_listing(self.db, dict(GOOD))
        finally:
            storage.BUSY_TIMEOUT = old
            holder.execute("ROLLBACK")
            holder.close()


class IndexTests(DbCase):
    def test_area_query_uses_index(self):
        with storage.open_db(self.db) as c:
            plan = " ".join(r[3] for r in c.execute(
                "EXPLAIN QUERY PLAN SELECT * FROM listings WHERE area='Hwayang-dong' AND rent<=450000"))
        self.assertIn("idx_listings_area_rent", plan)


if __name__ == "__main__":
    unittest.main()
