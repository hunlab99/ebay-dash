"""Thin wrapper around the eBay Browse API."""

from __future__ import annotations

import logging
from typing import Iterable, List, Optional, Sequence

import requests
from requests import Response

from .config import Settings, get_settings
from .sample_data import load_sample_items

LOGGER = logging.getLogger(__name__)


class EbayClient:
    """Client for eBay Browse item search."""

    def __init__(self, settings: Settings | None = None, session: requests.Session | None = None):
        self.settings = settings or get_settings()
        self.session = session or requests.Session()
        self.base_endpoint = f"{self.settings.base_url}/buy/browse/v1/item_summary/search"

    def _headers(self) -> dict:
        if not self.settings.oauth_token:
            raise RuntimeError("EBAY_OAUTH_TOKEN is required when not using sample data.")
        return {
            "Authorization": f"Bearer {self.settings.oauth_token}",
            "Content-Type": "application/json",
            "X-EBAY-C-MARKETPLACE-ID": self.settings.ebay_marketplace_id,
        }

    def search_items(
        self,
        keyword: str = "",
        category_ids: Optional[Sequence[str]] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        conditions: Optional[Sequence[str]] = None,
        sort: str = "-soldQuantity",
        limit: Optional[int] = None,
        max_pages: Optional[int] = None,
        use_sample: bool = False,
    ) -> List[dict]:
        """Fetch eBay items filtered by South Korea item location."""

        if use_sample:
            LOGGER.info("Loading sample items from local dataset.")
            return load_sample_items()

        limit = limit or self.settings.default_limit
        max_pages = max_pages or self.settings.max_pages
        filters = [f"itemLocationCountry:{self.settings.country_filter}"]
        if category_ids:
            filters.append(f"categoryIds:{{{','.join(category_ids)}}}")
        if min_price is not None or max_price is not None:
            lower = min_price if min_price is not None else 0
            upper = max_price if max_price is not None else ""
            filters.append(f"price:[{lower}..{upper}]")
        if conditions:
            filters.append(f"conditions:{{{','.join(conditions)}}}")

        params = {
            "q": keyword or self.settings.default_query,
            "limit": limit,
            "sort": sort,
            "filter": " AND ".join(filters),
        }

        items: List[dict] = []

        for page in range(max_pages):
            params["offset"] = page * limit
            response = self._request(params)
            summaries = response.json().get("itemSummaries", [])
            LOGGER.info("Fetched %s items on page %s", len(summaries), page)
            items.extend(summaries)
            if len(summaries) < limit:
                break
        return items

    def _request(self, params: dict) -> Response:
        response = self.session.get(
            self.base_endpoint,
            headers=self._headers(),
            params=params,
            timeout=self.settings.timeout_seconds,
        )
        if response.status_code >= 400:
            raise RuntimeError(f"eBay API error {response.status_code}: {response.text}")
        return response
