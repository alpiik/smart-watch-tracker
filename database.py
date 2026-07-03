from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

DB_PATH = Path(__file__).resolve().with_name('products.sqlite3')


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            '''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                price REAL NOT NULL,
                picture_href TEXT NOT NULL,
                source_url TEXT NOT NULL,
                scraped_at TEXT NOT NULL
            )
            '''
        )
        conn.execute('CREATE INDEX IF NOT EXISTS idx_products_price ON products(price)')
        conn.commit()


def replace_products(rows: Iterable[dict]) -> int:
    init_db()
    with get_connection() as conn:
        conn.execute('DELETE FROM products')
        count = 0
        for row in rows:
            conn.execute(
                '''
                INSERT INTO products (title, price, picture_href, source_url, scraped_at)
                VALUES (?, ?, ?, ?, ?)
                ''',
                (
                    row['title'],
                    row['price'],
                    row['picture_href'],
                    row['source_url'],
                    row['scraped_at'],
                ),
            )
            count += 1
        conn.commit()
    return count


def fetch_products(min_price: float | None = None) -> list[sqlite3.Row]:
    init_db()
    query = 'SELECT * FROM products'
    params: tuple[object, ...] = ()
    if min_price is not None:
        query += ' WHERE price > ?'
        params = (min_price,)
    query += ' ORDER BY price ASC, title ASC'
    with get_connection() as conn:
        return conn.execute(query, params).fetchall()
