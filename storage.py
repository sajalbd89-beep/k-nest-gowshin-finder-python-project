"""SQLite storage for K-Nest. Standard library only.

Every write runs inside one explicit transaction (BEGIN IMMEDIATE ... COMMIT).
If anything fails, or the program is interrupted (Ctrl+C), the transaction is rolled back.
"""
from __future__ import annotations

import os
import sqlite3
import time
from contextlib import contextmanager
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent


def _find_sql_dir() -> Path:
    for candidate in (BASE / "sql", BASE.parent / "sql"):
        if (candidate / "schema.sql").exists():
            return candidate
    raise FileNotFoundError("sql/schema.sql not found next to src/ or inside it")


SQL_DIR = _find_sql_dir()
DEFAULT_DB = Path(os.environ.get("KNEST_DB") or BASE / "knest.db")
BUSY_TIMEOUT = 10.0          # seconds a writer waits for another writer
MAX_COMMUNITY_ROWS = 200
RATE_LIMITS = {"USD_KRW": (800.0, 3000.0), "BDT_USD": (50.0, 300.0)}

COLUMNS = ("id", "name", "area", "station", "rent", "deposit", "minutes", "room_type", "gender",
           "bangla", "meals", "utilities", "min_stay", "note", "img", "source")
SELECT_LISTING = ("SELECT l.*, a.university FROM listings l "
                  "JOIN areas a ON a.name = l.area")


class ConflictError(Exception):
    """Someone else changed the same row first (optimistic lock failed)."""


class BusyError(Exception):
    """The database stayed locked by another writer."""


def connect(db_path) -> sqlite3.Connection:
    # isolation_level=None: we control transactions ourselves with BEGIN/COMMIT.
    conn = sqlite3.connect(str(db_path), timeout=BUSY_TIMEOUT, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def open_db(db_path):
    conn = connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction(conn: sqlite3.Connection):
    """BEGIN IMMEDIATE takes the write lock first, so read-then-write steps cannot interleave.

    SQLite runs transactions at SERIALIZABLE isolation. On any exception, including
    KeyboardInterrupt, everything done inside the block is rolled back.
    """
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def _with_retry(action, attempts: int = 3):
    """Run a write. If the database is locked, wait and try again, then give up."""
    for attempt in range(attempts):
        try:
            return action()
        except sqlite3.OperationalError as err:
            text = str(err).lower()
            if "locked" not in text and "busy" not in text:
                raise
            if attempt == attempts - 1:
                raise BusyError("The database is busy. Please try again.") from None
            time.sleep(0.2 * (attempt + 1))


# ---------------------------------------------------------------- setup
def init_db(db_path) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with open_db(db_path) as conn:
        conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT COUNT(*) FROM listings").fetchone()[0] == 0:
            seed = (SQL_DIR / "seed.sql").read_text(encoding="utf-8")
            try:
                conn.executescript("BEGIN IMMEDIATE;\n" + seed + "\nCOMMIT;")
            except BaseException:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise


# ---------------------------------------------------------------- reads
def load_listings(db_path) -> list[dict]:
    with open_db(db_path) as conn:
        return [dict(r) for r in conn.execute(SELECT_LISTING + " ORDER BY l.id")]


def find_listing(db_path, listing_id: str):
    with open_db(db_path) as conn:
        row = conn.execute(SELECT_LISTING + " WHERE l.id = ?", (listing_id,)).fetchone()
    return dict(row) if row else None


def get_rates(db_path) -> dict:
    with open_db(db_path) as conn:
        rows = conn.execute("SELECT pair, value, updated, version FROM rates").fetchall()
    rates = {r["pair"]: r["value"] for r in rows}
    rates["_updated"] = max((r["updated"] for r in rows), default="sample")
    rates["_versions"] = {r["pair"]: r["version"] for r in rows}
    return rates


# ---------------------------------------------------------------- writes
def insert_listing(db_path, clean: dict) -> str:
    """Save a student-added room. The new id (C001, C002...) is chosen inside the transaction."""
    def action():
        with open_db(db_path) as conn:
            with transaction(conn):
                total, next_no = conn.execute(
                    "SELECT COUNT(*), COALESCE(MAX(CAST(SUBSTR(id, 2) AS INTEGER)), 0) + 1 "
                    "FROM listings WHERE source = 'community'").fetchone()
                if total >= MAX_COMMUNITY_ROWS:
                    raise ValueError("The community list is full for this demo.")
                row = dict(clean, id=f"C{next_no:03d}", source="community")
                row["img"] = min(6, max(1, int(row.get("img", 1))))
                try:
                    conn.execute(
                        f"INSERT INTO listings ({','.join(COLUMNS)}) VALUES ({','.join('?' * len(COLUMNS))})",
                        [row[c] for c in COLUMNS])
                except sqlite3.IntegrityError as err:
                    raise ValueError(f"The room was not saved: {err}") from None
                return row["id"]
    return _with_retry(action)


def set_rates(db_path, updates: dict) -> None:
    """Change one or both rates in ONE transaction.

    updates = {"USD_KRW": (1450.0, expected_version), "BDT_USD": (121.0, expected_version)}
    If a version is old (someone else saved first) nothing is saved and ConflictError is raised.
    """
    if not updates:
        raise ValueError("no rate given")
    for pair, (value, _version) in updates.items():
        if pair not in RATE_LIMITS:
            raise ValueError("unknown rate")
        lo, hi = RATE_LIMITS[pair]
        if not lo <= value <= hi:
            raise ValueError(f"{pair} must be between {lo:g} and {hi:g}")

    def action():
        with open_db(db_path) as conn:
            with transaction(conn):
                for pair, (value, version) in updates.items():
                    cur = conn.execute(
                        "UPDATE rates SET value = ?, updated = ?, version = version + 1 "
                        "WHERE pair = ? AND version = ?",
                        (value, date.today().isoformat(), pair, version))
                    if cur.rowcount != 1:
                        raise ConflictError("Someone else changed the rates first. Reload and try again.")
    _with_retry(action)
