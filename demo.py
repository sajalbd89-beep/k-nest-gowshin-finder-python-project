"""Run one demo situation against a throw-away database (your real data is never touched).

    python3 demo.py normal       # 1. normal run
    python3 demo.py concurrent   # 2. many transactions at the same time
    python3 demo.py invalid      # 3. invalid input is rejected, nothing saved
    python3 demo.py rollback     # 4. interruption in the middle of a transaction -> rollback
"""
import os
import sys
import tempfile
import threading

import logic
import storage
from app import create_app

RAW = {"name": "Demo Rooms", "area": "Hwayang-dong", "station": "Konkuk Univ.", "rent": "420000",
       "deposit": "1000000", "minutes": "8", "room_type": "Window", "gender": "Any", "min_stay": "3"}


def fresh():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "demo.db")
    return path, create_app(path).test_client()


def normal():
    db, client = fresh()
    print("rooms at start     :", len(storage.load_listings(db)))
    r = client.get("/find?area=Hwayang-dong&max_rent=450000")
    print("GET /find          :", r.status_code)
    r = client.post("/add", data=RAW)
    print("POST /add          :", r.status_code, "->", r.headers.get("Location"))
    print("rooms after add    :", len(storage.load_listings(db)))
    print("Housing Score demo :", logic.score_listing(clean := logic.parse_listing(RAW))["total"], "/ 100")


def concurrent(n=20):
    db, _ = fresh()
    before = len(storage.load_listings(db))
    ids = []
    clean = logic.parse_listing(RAW)

    def work():
        ids.append(storage.insert_listing(db, dict(clean)))

    ts = [threading.Thread(target=work) for _ in range(n)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    print(f"{n} threads inserted at the same time")
    print("ids created        :", sorted(ids)[0], "...", sorted(ids)[-1])
    print("unique ids         :", len(set(ids)), "of", n)
    print("rooms before/after :", before, "/", len(storage.load_listings(db)))
    v = storage.get_rates(db)["_versions"]["USD_KRW"]
    storage.set_rates(db, {"USD_KRW": (1450.0, v)})
    try:
        storage.set_rates(db, {"USD_KRW": (1500.0, v)})
    except storage.ConflictError as err:
        print("second rate save   : blocked ->", err)
    print("USD_KRW now        :", storage.get_rates(db)["USD_KRW"])


def invalid():
    db, client = fresh()
    before = len(storage.load_listings(db))
    for label, over in [("negative rent", {"rent": "-5"}), ("text rent", {"rent": "abc"}),
                        ("unknown area", {"area": "Mars"}), ("empty name", {"name": ""})]:
        r = client.post("/add", data=dict(RAW, **over))
        print(f"{label:14s} -> HTTP {r.status_code}")
    print("unknown room       -> HTTP", client.get("/goshiwon/ZZZ").status_code)
    print("rate 5 (too low)   -> HTTP", client.post("/rates", data={"USD_KRW": "5", "BDT_USD": "121"}).status_code)
    print("rooms before/after :", before, "/", len(storage.load_listings(db)))


def rollback():
    db, _ = fresh()
    before = len(storage.load_listings(db))
    print("rooms before       :", before)
    try:
        with storage.open_db(db) as c:
            with storage.transaction(c):
                c.execute("DELETE FROM listings WHERE area = 'Hwayang-dong'")
                inside = c.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
                print("inside transaction :", inside, "(rows deleted, not committed)")
                raise KeyboardInterrupt          # same as pressing Ctrl+C
    except KeyboardInterrupt:
        print("interrupted!       : Ctrl+C simulated")
    print("rooms after        :", len(storage.load_listings(db)), "(rolled back)")


if __name__ == "__main__":
    fn = {"normal": normal, "concurrent": concurrent, "invalid": invalid, "rollback": rollback}.get(
        sys.argv[1] if len(sys.argv) > 1 else "")
    if not fn:
        sys.exit(__doc__)
    fn()
