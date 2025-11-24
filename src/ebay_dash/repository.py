"""Persistence layer for dashboard data."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import pandas as pd


@dataclass(slots=True)
class ItemRepository:
    """Handle SQLite persistence for items and category metrics."""

    db_path: Path

    def __post_init__(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS items (
                    item_id TEXT PRIMARY KEY,
                    title TEXT,
                    category_id TEXT,
                    category_name TEXT,
                    category_path TEXT,
                    seller_username TEXT,
                    seller_feedback_score REAL,
                    seller_feedback_percentage REAL,
                    price REAL,
                    currency TEXT,
                    sold_quantity INTEGER,
                    available_quantity INTEGER,
                    item_url TEXT,
                    image_url TEXT,
                    condition TEXT,
                    location_country TEXT,
                    location_city TEXT,
                    listing_marketplace TEXT,
                    listing_start TEXT,
                    listing_end TEXT,
                    shipping_types TEXT,
                    last_updated TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS category_metrics (
                    category_id TEXT PRIMARY KEY,
                    category_name TEXT,
                    total_listings INTEGER,
                    total_sold INTEGER,
                    gmv REAL,
                    avg_price REAL,
                    sell_through_ratio REAL,
                    seller_count INTEGER,
                    top_sellers TEXT,
                    last_refreshed TEXT
                )
                """
            )

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def upsert_items(self, items: Sequence[dict]) -> int:
        """Insert or update items."""

        if not items:
            return 0

        payload = [
            (
                item["item_id"],
                item["title"],
                item["category_id"],
                item["category_name"],
                item["category_path"],
                item["seller_username"],
                item.get("seller_feedback_score"),
                item.get("seller_feedback_percentage"),
                item.get("price"),
                item.get("currency"),
                item.get("sold_quantity"),
                item.get("available_quantity"),
                item.get("item_url"),
                item.get("image_url"),
                item.get("condition"),
                item.get("location_country"),
                item.get("location_city"),
                item.get("listing_marketplace"),
                item.get("listing_start"),
                item.get("listing_end"),
                ",".join(item.get("shipping_types", [])),
                item.get("last_updated"),
            )
            for item in items
        ]

        query = """
        INSERT INTO items (
            item_id, title, category_id, category_name, category_path,
            seller_username, seller_feedback_score, seller_feedback_percentage,
            price, currency, sold_quantity, available_quantity,
            item_url, image_url, condition,
            location_country, location_city, listing_marketplace,
            listing_start, listing_end, shipping_types, last_updated
        )
        VALUES (
            ?,?,?,?,?,?,?,?,?,?,
            ?,?,?,?,?,?,?,?,?,?,
            ?,?
        )
        ON CONFLICT(item_id) DO UPDATE SET
            title=excluded.title,
            category_id=excluded.category_id,
            category_name=excluded.category_name,
            category_path=excluded.category_path,
            seller_username=excluded.seller_username,
            seller_feedback_score=excluded.seller_feedback_score,
            seller_feedback_percentage=excluded.seller_feedback_percentage,
            price=excluded.price,
            currency=excluded.currency,
            sold_quantity=excluded.sold_quantity,
            available_quantity=excluded.available_quantity,
            item_url=excluded.item_url,
            image_url=excluded.image_url,
            condition=excluded.condition,
            location_country=excluded.location_country,
            location_city=excluded.location_city,
            listing_marketplace=excluded.listing_marketplace,
            listing_start=excluded.listing_start,
            listing_end=excluded.listing_end,
            shipping_types=excluded.shipping_types,
            last_updated=excluded.last_updated
        """

        with self._connect() as conn:
            conn.executemany(query, payload)
        return len(payload)

    def upsert_category_metrics(self, metrics: Sequence[dict]) -> int:
        if not metrics:
            return 0
        payload = [
            (
                metric["category_id"],
                metric["category_name"],
                metric["total_listings"],
                metric["total_sold"],
                metric["gmv"],
                metric["avg_price"],
                metric["sell_through_ratio"],
                metric["seller_count"],
                json.dumps(metric["top_sellers"]),
                metric["last_refreshed"],
            )
            for metric in metrics
        ]
        query = """
        INSERT INTO category_metrics (
            category_id, category_name, total_listings, total_sold, gmv,
            avg_price, sell_through_ratio, seller_count, top_sellers, last_refreshed
        ) VALUES (?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(category_id) DO UPDATE SET
            category_name=excluded.category_name,
            total_listings=excluded.total_listings,
            total_sold=excluded.total_sold,
            gmv=excluded.gmv,
            avg_price=excluded.avg_price,
            sell_through_ratio=excluded.sell_through_ratio,
            seller_count=excluded.seller_count,
            top_sellers=excluded.top_sellers,
            last_refreshed=excluded.last_refreshed
        """
        with self._connect() as conn:
            conn.executemany(query, payload)
        return len(payload)

    def read_items(self) -> pd.DataFrame:
        with self._connect() as conn:
            return pd.read_sql_query("SELECT * FROM items", conn)

    def read_category_metrics(self) -> pd.DataFrame:
        with self._connect() as conn:
            df = pd.read_sql_query("SELECT * FROM category_metrics", conn)
            if not df.empty:
                df["top_sellers"] = df["top_sellers"].apply(json.loads)
            return df
