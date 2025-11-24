"""Data normalization and KPI calculations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, List

import pandas as pd


def _safe_float(value):
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def normalize_item(raw: dict) -> dict:
    """Flatten eBay item summary into a consistent schema."""

    price = raw.get("price") or raw.get("currentBidPrice") or {}
    seller = raw.get("seller", {})
    location = raw.get("itemLocation", {})
    shipping = raw.get("shippingOptions") or []

    sold_quantity = raw.get("soldQuantity")
    if sold_quantity is None:
        # Fallback: assume portion of inventory sold if eBay omits soldQuantity.
        available = raw.get("estimatedAvailableQuantity")
        sold_quantity = max(int((available or 0) * 0.2), 0)

    return {
        "item_id": raw.get("itemId"),
        "title": raw.get("title"),
        "category_id": raw.get("categoryId"),
        "category_name": raw.get("categoryName"),
        "category_path": raw.get("categoryPath"),
        "seller_username": seller.get("username"),
        "seller_feedback_score": _safe_float(seller.get("feedbackScore")),
        "seller_feedback_percentage": _safe_float(seller.get("feedbackPercentage")),
        "price": _safe_float(price.get("value")),
        "currency": price.get("currency"),
        "sold_quantity": int(sold_quantity or 0),
        "available_quantity": int(raw.get("estimatedAvailableQuantity") or 0),
        "item_url": raw.get("itemWebUrl"),
        "image_url": (raw.get("image") or {}).get("imageUrl"),
        "condition": raw.get("condition"),
        "location_country": location.get("country"),
        "location_city": location.get("city"),
        "listing_marketplace": raw.get("listingMarketplaceId"),
        "listing_start": raw.get("listingStartDate"),
        "listing_end": raw.get("listingEndDate"),
        "shipping_types": [option.get("type") for option in shipping if option.get("type")],
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }


def normalize_items(raw_items: Iterable[dict]) -> List[dict]:
    return [normalize_item(item) for item in raw_items if item.get("itemId")]


def _sell_through_ratio(row) -> float:
    listed = max((row["available_quantity"] or 0) + (row["sold_quantity"] or 0), 1)
    return (row["sold_quantity"] or 0) / listed


def calculate_category_metrics(items: Iterable[dict]) -> List[dict]:
    """Aggregate category level KPIs."""

    df = pd.DataFrame(items)
    if df.empty:
        return []

    df["sell_through_ratio"] = df.apply(_sell_through_ratio, axis=1)
    df["gmv"] = df["price"].fillna(0) * df["sold_quantity"].fillna(0)

    grouped = (
        df.groupby(["category_id", "category_name"], dropna=False)
        .agg(
            total_listings=("item_id", "nunique"),
            total_sold=("sold_quantity", "sum"),
            gmv=("gmv", "sum"),
            avg_price=("price", "mean"),
            mean_sell_through=("sell_through_ratio", "mean"),
            seller_count=("seller_username", "nunique"),
        )
        .reset_index()
    )

    top_sellers = (
        df.groupby(["category_id", "seller_username"], dropna=False)
        .agg(total_sold=("sold_quantity", "sum"), avg_price=("price", "mean"))
        .reset_index()
    )

    metrics: List[dict] = []
    timestamp = datetime.now(timezone.utc).isoformat()

    for _, row in grouped.iterrows():
        cat_id = row["category_id"]
        seller_slice = (
            top_sellers[top_sellers["category_id"] == cat_id]
            .sort_values(by="total_sold", ascending=False)
            .head(3)
        )
        metrics.append(
            {
                "category_id": cat_id,
                "category_name": row["category_name"],
                "total_listings": int(row["total_listings"]),
                "total_sold": int(row["total_sold"]),
                "gmv": float(row["gmv"]),
                "avg_price": float(row["avg_price"]),
                "sell_through_ratio": float(row["mean_sell_through"]),
                "seller_count": int(row["seller_count"]),
                "top_sellers": [
                    {
                        "seller_username": seller_row["seller_username"],
                        "total_sold": int(seller_row["total_sold"]),
                        "avg_price": float(seller_row["avg_price"]),
                    }
                    for _, seller_row in seller_slice.iterrows()
                ],
                "last_refreshed": timestamp,
            }
        )
    return metrics
