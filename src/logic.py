"""K-Nest Goshiwon Finder - pure rules (no Flask, no database, no network).

Everything here is a plain function so it can be unit-tested on its own.
"""
from __future__ import annotations

import math

UNIVERSITIES = ("Konkuk", "Sejong", "Hanyang", "Yonsei", "Hongik", "Korea", "Kyung Hee")
AREAS = {
    "Hwayang-dong": "Konkuk",
    "Neung-dong": "Konkuk",
    "Jayang-dong": "Konkuk",
    "Gunja-dong": "Sejong",
    "Wangsimni": "Hanyang",
    "Sinchon": "Yonsei",
    "Hongdae": "Hongik",
    "Anam-dong": "Korea",
    "Hoegi": "Kyung Hee",
}
ROOM_TYPES = ("Standard", "Window", "Private bath")
GENDERS = ("Any", "Female only", "Male only")
CURRENCIES = ("KRW", "BDT", "USD")
SORTS = ("score", "rent_asc", "rent_desc", "deposit_asc", "distance")

DEFAULT_BUDGET = 500_000
DEFAULT_DEPOSIT_BUDGET = 1_000_000

# Weighted housing score (same weights as the K-Nest research paper)
W_AFFORD, W_DEPOSIT, W_PROX = 0.45, 0.30, 0.25

RENT_MIN, RENT_MAX = 100_000, 1_500_000
DEPOSIT_MAX = 5_000_000


# ---------------------------------------------------------------- parsing
def _to_int(raw, field: str) -> int:
    text = str(raw if raw is not None else "").strip().replace(",", "")
    if text == "":
        raise ValueError(f"{field} is required")
    try:
        return int(float(text)) if "." in text else int(text)
    except ValueError:
        raise ValueError(f"{field} must be a whole number") from None


def _to_flag(raw) -> int:
    text = str(raw if raw is not None else "").strip().lower()
    return 1 if text in {"1", "true", "yes", "y", "on"} else 0


def _choice(raw, field: str, allowed) -> str:
    value = str(raw if raw is not None else "").strip()
    for item in allowed:
        if item.lower() == value.lower():
            return item
    raise ValueError(f"{field} must be one of: {', '.join(allowed)}")


def parse_listing(raw: dict) -> dict:
    """Validate one listing (CSV row or web form) and return a clean dict.

    Raises ValueError with a readable message on the first bad field.
    """
    name = str(raw.get("name", "")).strip()
    if not 2 <= len(name) <= 60:
        raise ValueError("name must be 2-60 characters")
    area = _choice(raw.get("area"), "area", tuple(AREAS))
    university = str(raw.get("university") or "").strip() or AREAS[area]
    university = _choice(university, "university", UNIVERSITIES)
    rent = _to_int(raw.get("rent"), "rent")
    if not RENT_MIN <= rent <= RENT_MAX:
        raise ValueError(f"rent must be between {RENT_MIN:,} and {RENT_MAX:,} KRW")
    deposit = _to_int(raw.get("deposit"), "deposit")
    if not 0 <= deposit <= DEPOSIT_MAX:
        raise ValueError(f"deposit must be between 0 and {DEPOSIT_MAX:,} KRW")
    minutes = _to_int(raw.get("minutes"), "minutes to campus")
    if not 1 <= minutes <= 90:
        raise ValueError("minutes to campus must be between 1 and 90")
    min_stay = _to_int(raw.get("min_stay") or 1, "minimum stay")
    if not 1 <= min_stay <= 12:
        raise ValueError("minimum stay must be between 1 and 12 months")
    station = str(raw.get("station", "")).strip()[:60]
    note = str(raw.get("note", "")).strip()[:200]
    return {
        "name": name,
        "area": area,
        "university": university,
        "station": station,
        "rent": rent,
        "deposit": deposit,
        "minutes": minutes,
        "room_type": _choice(raw.get("room_type") or "Standard", "room type", ROOM_TYPES),
        "gender": _choice(raw.get("gender") or "Any", "gender rule", GENDERS),
        "bangla": _to_flag(raw.get("bangla")),
        "meals": _to_flag(raw.get("meals")),
        "utilities": _to_flag(raw.get("utilities")),
        "min_stay": min_stay,
        "note": note,
        "img": _to_int(raw.get("img") or 1, "img") if str(raw.get("img") or "1").strip().isdigit() else 1,
    }


def parse_filters(args) -> dict:
    """Read the /find query string. Raises ValueError for bad input."""
    f: dict = {}
    area = (args.get("area") or "").strip()
    if area:
        f["area"] = _choice(area, "area", tuple(AREAS))
    uni = (args.get("university") or "").strip()
    if uni:
        f["university"] = _choice(uni, "university", UNIVERSITIES)
    room = (args.get("room_type") or "").strip()
    if room:
        f["room_type"] = _choice(room, "room type", ROOM_TYPES)
    gender = (args.get("gender") or "").strip()
    if gender:
        f["gender"] = _choice(gender, "gender rule", GENDERS)
    for key, lo, hi in (("max_rent", 0, RENT_MAX), ("max_deposit", 0, DEPOSIT_MAX),
                        ("max_minutes", 1, 90), ("budget", 0, RENT_MAX)):
        text = (args.get(key) or "").strip()
        if text:
            value = _to_int(text, key.replace("_", " "))
            if not lo <= value <= hi:
                raise ValueError(f"{key.replace('_', ' ')} must be between {lo:,} and {hi:,}")
            f[key] = value
    for key in ("bangla", "meals", "utilities"):
        if _to_flag(args.get(key)):
            f[key] = 1
    sort = (args.get("sort") or "score").strip()
    f["sort"] = _choice(sort, "sort", SORTS)
    return f


# ---------------------------------------------------------------- filter / score
def filter_listings(listings: list[dict], f: dict) -> list[dict]:
    out = []
    for row in listings:
        if f.get("area") and row["area"] != f["area"]:
            continue
        if f.get("university") and row["university"] != f["university"]:
            continue
        if f.get("room_type") and row["room_type"] != f["room_type"]:
            continue
        if f.get("gender") and f["gender"] != "Any" and row["gender"] not in ("Any", f["gender"]):
            continue
        if "max_rent" in f and row["rent"] > f["max_rent"]:
            continue
        if "max_deposit" in f and row["deposit"] > f["max_deposit"]:
            continue
        if "max_minutes" in f and row["minutes"] > f["max_minutes"]:
            continue
        if any(f.get(k) and not row[k] for k in ("bangla", "meals", "utilities")):
            continue
        out.append(row)
    return out


def _afford(rent: int, budget: int) -> float:
    if budget <= 0:
        return 0.0
    ratio = rent / budget
    if ratio <= 0.6:
        return 100.0
    if ratio >= 1.2:
        return 0.0
    return 100.0 * (1.2 - ratio) / 0.6


def _deposit_fit(deposit: int, deposit_budget: int) -> float:
    if deposit <= deposit_budget:
        return 100.0
    if deposit_budget <= 0:
        return 0.0
    over = deposit / deposit_budget - 1.0
    return max(0.0, 100.0 * (1.0 - over))


def _proximity(minutes: int) -> float:
    if minutes <= 5:
        return 100.0
    if minutes >= 45:
        return 0.0
    return 100.0 * (45 - minutes) / 40.0


def score_listing(row: dict, budget: int = DEFAULT_BUDGET,
                  deposit_budget: int = DEFAULT_DEPOSIT_BUDGET) -> dict:
    """Weighted Housing Score: 45% affordability, 30% deposit fit, 25% proximity."""
    a = _afford(row["rent"], budget)
    d = _deposit_fit(row["deposit"], deposit_budget)
    p = _proximity(row["minutes"])
    total = round(W_AFFORD * a + W_DEPOSIT * d + W_PROX * p)
    return {"total": total, "afford": round(a), "deposit": round(d), "prox": round(p)}


def rank_listings(listings: list[dict], sort: str = "score", budget: int = DEFAULT_BUDGET,
                  deposit_budget: int = DEFAULT_DEPOSIT_BUDGET) -> list[dict]:
    scored = []
    for row in listings:
        item = dict(row)
        item["score"] = score_listing(row, budget, deposit_budget)
        scored.append(item)
    keys = {
        "score": lambda r: (-r["score"]["total"], r["rent"], r["id"]),
        "rent_asc": lambda r: (r["rent"], r["id"]),
        "rent_desc": lambda r: (-r["rent"], r["id"]),
        "deposit_asc": lambda r: (r["deposit"], r["rent"], r["id"]),
        "distance": lambda r: (r["minutes"], r["rent"], r["id"]),
    }
    if sort not in keys:
        raise ValueError("unknown sort")
    return sorted(scored, key=keys[sort])


def score_label(total: int) -> str:
    if total >= 80:
        return "Excellent"
    if total >= 60:
        return "Good"
    if total >= 40:
        return "Fair"
    return "Weak"


def move_in_cost(row: dict) -> dict:
    """What a student pays on day one."""
    first_month = row["rent"]
    total = row["deposit"] + first_month
    return {"deposit": row["deposit"], "first_month": first_month, "total": total,
            "yearly_rent": row["rent"] * 12}


def summarize_listings(listings: list[dict]) -> dict:
    if not listings:
        return {"count": 0, "avg_rent": 0, "min_rent": 0, "zero_deposit": 0, "bangla": 0}
    rents = [r["rent"] for r in listings]
    return {
        "count": len(listings),
        "avg_rent": round(sum(rents) / len(rents)),
        "min_rent": min(rents),
        "zero_deposit": sum(1 for r in listings if r["deposit"] == 0),
        "bangla": sum(1 for r in listings if r["bangla"]),
    }


# ---------------------------------------------------------------- currency
def krw_per_unit(code: str, rates: dict) -> float:
    """How many KRW one unit of `code` is worth.

    rates: {"USD_KRW": 1400, "BDT_USD": 122}  (BDT_USD = takas per 1 US dollar)
    """
    if code == "KRW":
        return 1.0
    if code == "USD":
        return float(rates["USD_KRW"])
    if code == "BDT":
        return float(rates["USD_KRW"]) / float(rates["BDT_USD"])
    raise ValueError("currency must be KRW, BDT or USD")


def convert_amount(amount: float, src: str, dst: str, rates: dict) -> float:
    if amount < 0:
        raise ValueError("amount cannot be negative")
    krw = amount * krw_per_unit(src, rates)
    return krw / krw_per_unit(dst, rates)


def format_money(value: float, code: str) -> str:
    if code == "USD":
        return f"${value:,.2f}"
    if code == "BDT":
        return f"৳{value:,.0f}"
    return f"₩{value:,.0f}"


# ---------------------------------------------------------------- lease risk
def lease_risk(prior_debt: int, deposit: int, building_value: int) -> dict:
    """Risk = (prior debt + deposit) / building value * 100.

    SAFE < 60, MODERATE 60-75, HIGH > 75.
    """
    if building_value <= 0:
        raise ValueError("building value must be more than 0")
    if prior_debt < 0 or deposit < 0:
        raise ValueError("debt and deposit cannot be negative")
    pct = (prior_debt + deposit) / building_value * 100
    if pct < 60:
        level, advice = "SAFE", "Debt on the building is low. Still check the registry on the day you sign."
    elif pct <= 75:
        level, advice = "MODERATE", "Ask for the registry (deunggibudeungbon) again right before paying and ask about deposit insurance."
    else:
        level, advice = "HIGH", "Do not pay yet. If the building is sold, your deposit may not come back. Look for another room."
    return {"percent": round(pct, 1), "level": level, "advice": advice}


def gauge_angle(percent: float) -> int:
    """Needle angle for a 0-100% gauge: -90 (left) to +90 (right)."""
    pct = max(0.0, min(100.0, percent))
    return round(-90 + 180 * pct / 100)


# ---------------------------------------------------------------- runway
def runway(savings: int, deposit: int, allowance: int, hours_week: int, wage: int,
           rent: int, living: int, months: int = 6) -> dict:
    """Month-by-month balance. Work income = hours * wage * 52/12."""
    for label, v in (("savings", savings), ("deposit", deposit), ("allowance", allowance),
                     ("hours per week", hours_week), ("wage", wage), ("rent", rent),
                     ("living cost", living)):
        if v < 0:
            raise ValueError(f"{label} cannot be negative")
    if hours_week > 60:
        raise ValueError("hours per week must be 60 or less")
    income = allowance + round(hours_week * wage * 52 / 12)
    spend = rent + living
    balance = savings - deposit
    rows = []
    broke_month = None
    for m in range(1, months + 1):
        balance += income - spend
        rows.append({"month": m, "balance": balance})
        if balance < 0 and broke_month is None:
            broke_month = m
    return {"income": income, "spend": spend, "start": savings - deposit,
            "rows": rows, "broke_month": broke_month, "monthly_net": income - spend}


def d2_hours_note(hours_week: int, weeks_semester: bool = True) -> str:
    """Simple D-2 reminder used on the calculator page (sample rule, check Hi Korea)."""
    if hours_week > 25:
        return "Over 25 h/week is above the usual D-2 limit. Check Hi Korea before you work."
    if hours_week > 10:
        return "Above 10 h/week usually needs a TOPIK level or permission. Check Hi Korea."
    return "Within the common starting limit. Always confirm on Hi Korea."
