"""Streamlit dashboard for South Korea-focused eBay sellers."""

from __future__ import annotations

import json
from typing import List

import pandas as pd
import streamlit as st

from .config import get_settings
from .repository import ItemRepository


st.set_page_config(page_title="eBay Korea Seller Radar", layout="wide")


@st.cache_data(ttl=300)
def load_data():
    settings = get_settings()
    repo = ItemRepository(settings.db_path)
    return repo.read_items(), repo.read_category_metrics()


def filter_items(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        st.warning("데이터가 없습니다. CLI로 `ingest`를 먼저 실행하세요.")
        st.stop()

    categories = sorted(df["category_name"].dropna().unique().tolist())
    default_categories = categories[: min(3, len(categories))] if categories else []
    selected_categories = st.multiselect("카테고리 필터", categories, default=default_categories)
    if not selected_categories:
        selected_categories = categories or df["category_name"].dropna().unique().tolist()

    price_min = float(df["price"].min() or 0)
    price_max = float(df["price"].max() or 1)
    price_range = st.slider("가격 범위 (USD)", price_min, price_max, (price_min, price_max))

    seller_keyword = st.text_input("셀러 검색", "")

    filtered = df[
        df["category_name"].isin(selected_categories) & df["price"].between(*price_range)
    ]
    if seller_keyword:
        filtered = filtered[
            filtered["seller_username"].fillna("").str.contains(seller_keyword, case=False)
        ]
    return filtered


def render_category_section(metrics: pd.DataFrame):
    st.subheader("카테고리 KPI")
    if metrics.empty:
        st.info("카테고리 지표가 없습니다.")
        return

    top_n = st.slider("Top N 선택", 3, 10, 5)
    sorted_df = metrics.sort_values("sell_through_ratio", ascending=False).head(top_n)

    st.dataframe(
        sorted_df[
            [
                "category_name",
                "sell_through_ratio",
                "total_listings",
                "total_sold",
                "gmv",
                "avg_price",
            ]
        ],
        use_container_width=True,
    )

    st.bar_chart(sorted_df.set_index("category_name")["sell_through_ratio"])


def render_seller_table(df: pd.DataFrame):
    st.subheader("셀러 상세")
    seller_group = (
        df.groupby("seller_username")
        .agg(
            total_listings=("item_id", "nunique"),
            total_sold=("sold_quantity", "sum"),
            avg_price=("price", "mean"),
            feedback_score=("seller_feedback_score", "mean"),
        )
        .sort_values("total_sold", ascending=False)
    )
    st.dataframe(seller_group, use_container_width=True)


def render_item_cards(df: pd.DataFrame):
    st.subheader("추천 리스팅")
    for _, row in df.head(8).iterrows():
        col1, col2, col3 = st.columns([2, 4, 2])
        with col1:
            if row["image_url"]:
                st.image(row["image_url"], width=120)
        with col2:
            st.markdown(f"**[{row['title']}]({row['item_url']})**")
            st.caption(f"{row['category_name']} · {row['condition']}")
            st.write(f"판매 수량: {row['sold_quantity']} | 재고: {row['available_quantity']}")
        with col3:
            price_value = row["price"] if pd.notna(row["price"]) else 0.0
            st.metric("가격 (USD)", f"{price_value:.2f}")
            st.metric("셀러", row["seller_username"])
        st.divider()


def main():
    items, metrics = load_data()
    filtered_items = filter_items(items)

    col_left, col_right = st.columns([2, 1])
    with col_left:
        render_category_section(metrics)
    with col_right:
        render_seller_table(filtered_items)

    render_item_cards(filtered_items)


if __name__ == "__main__":
    main()
