"""
gamige.com price scraper for Georgia grocery/pharmacy products.

Uses gamige.com's own JSON search API:
    https://gamige.com/api/search?q=<query>

Returns product name, per-store prices (dict), old prices, barcode, slug, category.
"""

import time
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional

import requests


BASE_URL = "https://gamige.com"
SEARCH_API = f"{BASE_URL}/api/search"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "ka-GE,ka;q=0.9,en;q=0.8",
}

# Common Georgian staple products mapped to English fallbacks
# Used when gamige returns 0 results for a Georgian word
GEORGIAN_FALLBACKS = {
    "კვერცხი": ["eggs", "kvertschi"],
    "პური": ["bread"],
    "რძე": ["milk"],
    "creased": ["eggs"],
}


@dataclass
class StorePrice:
    """Price for a product at a specific store."""
    store: str
    current_price: float
    original_price: Optional[float] = None
    discount_pct: Optional[int] = None


@dataclass
class ProductPriceData:
    """Complete price data for one product across all stores."""
    product_id: str
    name: str
    size: Optional[str]
    category: Optional[str]
    barcode: Optional[str]
    stores: list[StorePrice]
    lowest_price: float
    highest_price: float
    cheapest_store: Optional[str]
    most_expensive_store: Optional[str]
    scraped_at: str

    def savings_vs_most_expensive(self) -> float:
        return round(self.highest_price - self.lowest_price, 2)

    def to_dict(self):
        return asdict(self)


class GamigeScraper:
    """Scraper for gamige.com price data via JSON API."""

    def __init__(self, delay: float = 0.5):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    def search(self, query: str) -> list[ProductPriceData]:
        """
        Search gamige.com for products matching query.
        Falls back to English variants if Georgian returns 0 results.
        Returns list of ProductPriceData sorted by lowest price ascending.
        """
        results = self._fetch_search_results(query)
        if results:
            return self._build_products(results)

        # Fallback: try English variants for known Georgian staples
        fallback_queries = GEORGIAN_FALLBACKS.get(query.strip(), [])
        for fallback in fallback_queries:
            results = self._fetch_search_results(fallback)
            if results:
                return self._build_products(results)

        return []

    def _fetch_search_results(self, query: str) -> list[dict]:
        """Fetch raw JSON results from gamige search API."""
        try:
            resp = self.session.get(
                SEARCH_API,
                params={"q": query},
                timeout=20,
            )
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException:
            return []
        except ValueError:
            return []
        return data.get("results", []) or []

    def _build_products(self, results: list[dict]) -> list[ProductPriceData]:
        """Convert raw API results to ProductPriceData objects."""
        products: list[ProductPriceData] = []
        for item in results:
            prices_raw = item.get("prices", {}) or {}
            old_prices_raw = item.get("oldPrices", {}) or {}

            stores: list[StorePrice] = []
            for store_name, price in prices_raw.items():
                original = old_prices_raw.get(store_name)
                discount_pct = None
                if original and original > 0:
                    discount_pct = int(round((original - price) / original * 100))
                stores.append(
                    StorePrice(
                        store=store_name,
                        current_price=float(price),
                        original_price=float(original) if original else None,
                        discount_pct=discount_pct,
                    )
                )

            if not stores:
                continue

            prices = [s.current_price for s in stores]
            cheapest_store = min(stores, key=lambda s: s.current_price).store
            most_expensive_store = max(stores, key=lambda s: s.current_price).store

            products.append(
                ProductPriceData(
                    product_id=item.get("id", ""),
                    name=item.get("name", ""),
                    size=item.get("size") or None,
                    category=item.get("category") or None,
                    barcode=item.get("barcode") or None,
                    stores=stores,
                    lowest_price=min(prices),
                    highest_price=max(prices),
                    cheapest_store=cheapest_store,
                    most_expensive_store=most_expensive_store,
                    scraped_at=datetime.now().isoformat(),
                )
            )

        products.sort(key=lambda p: p.lowest_price)
        return products


def demo():
    """Quick demo."""
    scraper = GamigeScraper(delay=0.5)
    for q in ["ბედენი", "კვერცხი", "მილი"]:
        products = scraper.search(q)
        print(f"{q}: {len(products)} products")
        if products:
            p = products[0]
            print(f"  Best: {p.name} -> {p.cheapest_store} @ {p.lowest_price} GEL")


if __name__ == "__main__":
    demo()