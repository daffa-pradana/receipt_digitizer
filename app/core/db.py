import json
from contextlib import closing
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values

from app import config
from app.core.extract import CATEGORY_RECORDS, normalize_merchant_key

BRANDS_ID_FILE = Path(__file__).resolve().parents[2] / "data" / "brands_id.json"

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id               SERIAL PRIMARY KEY,
    source_file      TEXT,
    merchant         TEXT,
    category         TEXT NOT NULL DEFAULT 'Uncategorised',
    amount           NUMERIC(14,2) NOT NULL,
    transaction_date DATE,
    raw_text         TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ADD COLUMN IF NOT EXISTS: CREATE TABLE IF NOT EXISTS above is a no-op on
-- a transactions table that already existed pre-Phase-8.1, so the new
-- column needs its own idempotent migration for databases created before
-- this column existed.
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS transaction_date DATE;

CREATE TABLE IF NOT EXISTS merchant_categories (
    merchant_key    TEXT PRIMARY KEY,
    display_name    TEXT,
    category        TEXT NOT NULL,
    source          TEXT NOT NULL,
    times_confirmed INT  NOT NULL DEFAULT 1,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""


def get_connection():
    return psycopg2.connect(
        host=config.POSTGRES_HOST,
        port=config.POSTGRES_PORT,
        dbname=config.POSTGRES_DB,
        user=config.POSTGRES_USER,
        password=config.POSTGRES_PASSWORD,
    )


def init_schema() -> None:
    with closing(get_connection()) as conn, conn, conn.cursor() as cur:
        cur.execute(SCHEMA)
    _seed_merchant_categories()
    _seed_nsi_brands()


def _seed_merchant_categories() -> None:
    """Seed merchant_categories from data/categories.json, source='seed'.

    ON CONFLICT DO NOTHING: idempotent and never clobbers a user correction
    (source='user') already stored under the same merchant_key.
    """
    rows = [
        (normalize_merchant_key(keyword), keyword.title(), record["id"], "seed")
        for record in CATEGORY_RECORDS
        for keyword in record["keywords"]
    ]
    _upsert_seed_rows(rows)


def _seed_nsi_brands() -> None:
    """Seed merchant_categories from data/brands_id.json, source='nsi'.

    That file is a build-time snapshot (scripts/import_nsi.py), committed to
    the repo like categories.json - not fetched over the network here. If
    it hasn't been generated yet, seeding just skips this source.
    """
    if not BRANDS_ID_FILE.exists():
        return

    data = json.loads(BRANDS_ID_FILE.read_text(encoding="utf-8"))
    rows = [
        (normalize_merchant_key(brand["name"]), brand["name"], brand["category"], "nsi")
        for brand in data.get("brands", [])
    ]
    _upsert_seed_rows(rows)


def _upsert_seed_rows(rows: list[tuple[str, str, str, str]]) -> None:
    """INSERT ... ON CONFLICT DO NOTHING for seed/nsi rows.

    Idempotent and never clobbers a user correction (source='user') already
    stored under the same merchant_key - a plain "first write wins" is fine
    here since seed/nsi rows are re-derived from the same static files every
    time, not something a user needs re-confirmed.
    """
    if not rows:
        return

    with closing(get_connection()) as conn, conn, conn.cursor() as cur:
        execute_values(
            cur,
            """
            INSERT INTO merchant_categories (merchant_key, display_name, category, source)
            VALUES %s
            ON CONFLICT (merchant_key) DO NOTHING
            """,
            rows,
        )


def get_merchant_category_lookup() -> dict[str, str]:
    """{merchant_key: category_id} for every known merchant (seed + nsi + user)."""
    with closing(get_connection()) as conn, conn, conn.cursor() as cur:
        cur.execute("SELECT merchant_key, category FROM merchant_categories")
        return dict(cur.fetchall())


def upsert_merchant_categories(entries: list[tuple[str, str, str]]) -> None:
    """Write back confirmed (merchant_key, display_name, category_id) rows, source='user'.

    A user correction always overwrites a seeded/nsi row for the same key -
    this is the mechanism that makes an unrecognised merchant (e.g. "Circle
    K") get remembered correctly after being fixed once in the review table.
    """
    if not entries:
        return

    with closing(get_connection()) as conn, conn, conn.cursor() as cur:
        execute_values(
            cur,
            """
            INSERT INTO merchant_categories (merchant_key, display_name, category, source)
            VALUES %s
            ON CONFLICT (merchant_key) DO UPDATE SET
                category = EXCLUDED.category,
                display_name = EXCLUDED.display_name,
                source = 'user',
                times_confirmed = merchant_categories.times_confirmed + 1,
                updated_at = now()
            """,
            [(key, name, category, "user") for key, name, category in entries],
        )


def insert_transactions(rows: list[dict]) -> None:
    if not rows:
        return

    values = [
        (
            row.get("source_file"),
            row.get("merchant"),
            row.get("category") or "Uncategorised",
            row["amount"],
            row.get("transaction_date"),
            row.get("raw_text"),
        )
        for row in rows
    ]

    with closing(get_connection()) as conn, conn, conn.cursor() as cur:
        execute_values(
            cur,
            """
            INSERT INTO transactions (source_file, merchant, category, amount, transaction_date, raw_text)
            VALUES %s
            """,
            values,
        )


def spending_by_category() -> list[tuple[str, float]]:
    with closing(get_connection()) as conn, conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT category, SUM(amount)
            FROM transactions
            GROUP BY category
            ORDER BY SUM(amount) DESC
            """
        )
        return cur.fetchall()
