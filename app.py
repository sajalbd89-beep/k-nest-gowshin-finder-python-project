"""K-Nest Goshiwon Finder - Flask app.

Run (professor's server):  .venv/bin/flask --app app run --host 0.0.0.0 --port YOUR_PORT
Run (own computer):        python app.py
"""
from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

import logic
import storage

# Schematic map positions (0-100 box). Not to scale on purpose.
MAP_PINS = {
    "Hwayang-dong": (50, 52),
    "Neung-dong": (70, 30),
    "Jayang-dong": (66, 66),
    "Gunja-dong": (84, 40),
    "Wangsimni": (14, 36),
    "Hongdae": (6, 74),
    "Sinchon": (10, 56),
    "Anam-dong": (28, 12),
    "Hoegi": (46, 8),
}


def create_app(db_path=None) -> Flask:
    app = Flask(__name__)
    app.config["DB_PATH"] = str(db_path or storage.DEFAULT_DB)
    storage.init_db(app.config["DB_PATH"])  # flask run never calls main(), so init here

    def db():
        return app.config["DB_PATH"]

    @app.context_processor
    def inject_globals():
        rates = storage.get_rates(db())
        return {
            "rates": {k: v for k, v in rates.items() if not k.startswith("_")},
            "rate_versions": rates["_versions"],
            "rates_updated": rates["_updated"],
            "krw_per": {c: logic.krw_per_unit(c, rates) for c in logic.CURRENCIES},
            "fmt": logic.format_money,
            "score_label": logic.score_label,
            "CURRENCIES": logic.CURRENCIES,
        }

    # ------------------------------------------------------------ pages
    @app.route("/")
    def home():
        listings = storage.load_listings(db())
        ranked = logic.rank_listings(listings, "score")
        stats = logic.summarize_listings(listings)
        konkuk = [r for r in ranked if r["university"] == "Konkuk"]
        counts = {}
        for r in listings:
            counts[r["area"]] = counts.get(r["area"], 0) + 1
        return render_template("home.html", featured=konkuk[:3], stats=stats, counts=counts,
                               pins=MAP_PINS, areas=logic.AREAS, nav="home")

    @app.route("/find")
    def find():
        try:
            f = logic.parse_filters(request.args)
        except ValueError as err:
            return render_template("error.html", code=400, title="That filter doesn't work",
                                   message=str(err), nav="find"), 400
        budget = f.get("budget", logic.DEFAULT_BUDGET)
        deposit_budget = f.get("max_deposit", logic.DEFAULT_DEPOSIT_BUDGET)
        found = logic.filter_listings(storage.load_listings(db()), f)
        ranked = logic.rank_listings(found, f["sort"], budget, deposit_budget)
        return render_template("find.html", results=ranked, f=f, budget=budget,
                               stats=logic.summarize_listings(found), areas=logic.AREAS,
                               universities=logic.UNIVERSITIES, room_types=logic.ROOM_TYPES,
                               genders=logic.GENDERS, sorts=logic.SORTS, nav="find")

    @app.route("/goshiwon/<listing_id>")
    def detail(listing_id):
        row = storage.find_listing(db(), listing_id)
        if row is None:
            abort(404)
        try:
            budget = int(request.args.get("budget", logic.DEFAULT_BUDGET))
        except ValueError:
            budget = logic.DEFAULT_BUDGET
        budget = min(max(budget, 100_000), logic.RENT_MAX)
        row["score"] = logic.score_listing(row, budget)
        return render_template("detail.html", g=row, cost=logic.move_in_cost(row),
                               budget=budget, nav="find")

    @app.route("/calculator")
    def calculator():
        values = {"savings": "6000000", "deposit": "", "allowance": "500000",
                  "hours": "10", "wage": "10320", "rent": "", "living": "400000"}
        listing = None
        lid = request.args.get("listing")
        if lid:
            listing = storage.find_listing(db(), lid)
            if listing:
                values["rent"] = str(listing["rent"])
                values["deposit"] = str(listing["deposit"])
        for key in values:
            if request.args.get(key) is not None:
                values[key] = request.args.get(key, "").strip()
        values["rent"] = values["rent"] or "400000"
        values["deposit"] = values["deposit"] or "0"
        result, error, note = None, None, None
        if request.args.get("run"):
            try:
                nums = {k: logic._to_int(values[k], k) for k in values}
                result = logic.runway(nums["savings"], nums["deposit"], nums["allowance"],
                                      nums["hours"], nums["wage"], nums["rent"], nums["living"])
                note = logic.d2_hours_note(nums["hours"])
                peak = max([abs(result["start"])] + [abs(r["balance"]) for r in result["rows"]] + [1])
                for r in result["rows"]:
                    r["h"] = round((100 if r["balance"] >= 0 else 50) * abs(r["balance"]) / peak, 1)
                result["peak"] = peak
            except ValueError as err:
                error = str(err)
        status = 400 if error else 200
        return render_template("calculator.html", v=values, result=result, error=error,
                               note=note, listing=listing, nav="calc"), status

    @app.route("/lease-check")
    def lease_check():
        values = {"debt": "", "deposit": "", "value": ""}
        for key in values:
            values[key] = request.args.get(key, "").strip()
        result, error = None, None
        if request.args.get("run"):
            try:
                result = logic.lease_risk(logic._to_int(values["debt"] or "0", "prior debt"),
                                          logic._to_int(values["deposit"] or "0", "deposit"),
                                          logic._to_int(values["value"], "building value"))
                result["angle"] = logic.gauge_angle(result["percent"])
            except ValueError as err:
                error = str(err)
        return render_template("lease.html", v=values, result=result, error=error,
                               nav="lease"), (400 if error else 200)

    @app.route("/add", methods=["GET", "POST"])
    def add():
        form = {k: "" for k in ("name", "area", "station", "rent", "deposit", "minutes",
                                "room_type", "gender", "min_stay", "note")}
        error = None
        if request.method == "POST":
            form.update({k: request.form.get(k, "") for k in form})
            raw = dict(request.form)
            for flag in ("bangla", "meals", "utilities"):
                raw[flag] = "1" if request.form.get(flag) else "0"
            try:
                clean = logic.parse_listing(raw)
                clean["img"] = 1 + (len(clean["name"]) % 6)
                new_id = storage.insert_listing(db(), clean)
                return redirect(url_for("detail", listing_id=new_id))
            except storage.BusyError as err:
                error = str(err)
                return render_template("add.html", form=form, error=error, areas=logic.AREAS,
                                       room_types=logic.ROOM_TYPES, genders=logic.GENDERS,
                                       nav="add"), 503
            except ValueError as err:
                error = str(err)
        return render_template("add.html", form=form, error=error, areas=logic.AREAS,
                               room_types=logic.ROOM_TYPES, genders=logic.GENDERS,
                               nav="add"), (400 if error else 200)

    @app.route("/rates", methods=["POST"])
    def rates_update():
        try:
            versions = storage.get_rates(db())["_versions"]
            updates = {}
            for pair in ("USD_KRW", "BDT_USD"):
                updates[pair] = (float(request.form.get(pair, "")),
                                 int(request.form.get(pair + "_version", versions[pair])))
            storage.set_rates(db(), updates)
        except storage.ConflictError as err:
            return render_template("error.html", code=409, title="Rates changed meanwhile",
                                   message=str(err), nav="calc"), 409
        except storage.BusyError as err:
            return render_template("error.html", code=503, title="Database busy",
                                   message=str(err), nav="calc"), 503
        except ValueError as err:
            return render_template("error.html", code=400, title="Rate not saved",
                                   message=str(err), nav="calc"), 400
        return redirect(url_for("calculator"))

    @app.route("/about")
    def about():
        return render_template("about.html", nav="about")

    # ------------------------------------------------------------ JSON API
    @app.route("/api/goshiwon")
    def api_goshiwon():
        try:
            f = logic.parse_filters(request.args)
        except ValueError as err:
            return jsonify(error=str(err)), 400
        found = logic.filter_listings(storage.load_listings(db()), f)
        ranked = logic.rank_listings(found, f["sort"], f.get("budget", logic.DEFAULT_BUDGET),
                                     f.get("max_deposit", logic.DEFAULT_DEPOSIT_BUDGET))
        return jsonify(count=len(ranked), results=ranked)

    @app.route("/api/convert")
    def api_convert():
        try:
            amount = float(request.args.get("amount", ""))
            src = request.args.get("from", "KRW").upper()
            dst = request.args.get("to", "USD").upper()
            value = logic.convert_amount(amount, src, dst, storage.get_rates(db()))
        except ValueError as err:
            return jsonify(error=str(err) or "amount must be a number"), 400
        return jsonify(amount=amount, from_=src, to=dst, value=round(value, 2))

    @app.route("/api/lease-risk")
    def api_lease():
        try:
            result = logic.lease_risk(logic._to_int(request.args.get("debt") or "0", "prior debt"),
                                      logic._to_int(request.args.get("deposit") or "0", "deposit"),
                                      logic._to_int(request.args.get("value"), "building value"))
        except ValueError as err:
            return jsonify(error=str(err)), 400
        return jsonify(result)

    @app.route("/health")
    def health():
        return jsonify(status="ok", listings=len(storage.load_listings(db())))

    # ------------------------------------------------------------ errors
    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404, title="We can't find that page",
                               message="The room or page you asked for does not exist.", nav=""), 404

    @app.errorhandler(500)
    def server_error(_e):
        return render_template("error.html", code=500, title="Something went wrong",
                               message="Please go back and try again.", nav=""), 500

    return app


app = create_app()

if __name__ == "__main__":
    # Local use only. On the course server use `flask --app app run` WITHOUT --debug.
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
