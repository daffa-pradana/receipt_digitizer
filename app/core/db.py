from contextlib import closing

import psycopg2
from psycopg2.extras import execute_values

from app import config
from app.core.extract import CATEGORY_RECORDS, normalize_merchant_key

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id          SERIAL PRIMARY KEY,
    source_file TEXT,
    merchant    TEXT,
    category    TEXT NOT NULL DEFAULT 'Uncategorised',
    amount      NUMERIC(14,2) NOT NULL,
    raw_text    TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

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
            row.get("raw_text"),
        )
        for row in rows
    ]

    with closing(get_connection()) as conn, conn, conn.cursor() as cur:
        execute_values(
            cur,
            """
            INSERT INTO transactions (source_file, merchant, category, amount, raw_text)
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
