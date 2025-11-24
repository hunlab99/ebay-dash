"""CLI entry point for ingestion workflows."""

from __future__ import annotations

import argparse
import logging
from typing import List

from .aggregations import calculate_category_metrics, normalize_items
from .config import get_settings
from .ebay_client import EbayClient
from .repository import ItemRepository

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s - %(message)s",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="eBay South Korea dashboard CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest = subparsers.add_parser("ingest", help="Fetch and persist items")
    ingest.add_argument("--keyword", type=str, default="", help="Search keyword")
    ingest.add_argument("--category-ids", nargs="*", default=[], help="Category IDs")
    ingest.add_argument("--conditions", nargs="*", default=[], help="Condition IDs")
    ingest.add_argument("--min-price", type=float, default=None, help="Minimum price")
    ingest.add_argument("--max-price", type=float, default=None, help="Maximum price")
    ingest.add_argument("--max-pages", type=int, default=None, help="Max pagination pages")
    ingest.add_argument("--limit", type=int, default=None, help="Page size")
    ingest.add_argument(
        "--use-sample",
        action="store_true",
        help="Use local sample dataset instead of real API",
    )
    return parser.parse_args()


def ingest_command(args: argparse.Namespace) -> None:
    settings = get_settings()
    client = EbayClient(settings=settings)

    raw_items = client.search_items(
        keyword=args.keyword,
        category_ids=args.category_ids,
        min_price=args.min_price,
        max_price=args.max_price,
        conditions=args.conditions,
        limit=args.limit,
        max_pages=args.max_pages,
        use_sample=args.use_sample,
    )

    normalized = normalize_items(raw_items)
    repo = ItemRepository(settings.db_path)

    inserted = repo.upsert_items(normalized)
    metrics = calculate_category_metrics(normalized)
    repo.upsert_category_metrics(metrics)

    logging.info("Stored %s items and %s category metrics", inserted, len(metrics))


def main() -> None:
    args = parse_args()
    if args.command == "ingest":
        ingest_command(args)


if __name__ == "__main__":
    main()
