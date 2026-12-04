"""
Dazoge.com price scraper for Tbilisi grocery/pharmacy products.

Data source:
- Category/search pages: https://dazoge.info/search?q=<query>
- Product pages: https://dazoge.info/product/<barcode>/<slug>
  - Full schema.org Product with AggregateOffer (lowPrice, highPrice, offerCount)
  - GTIN / SKU
  - Per-store Offer blocks with current/old price, discount, availability
"""

import re
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://dazoge.info"
SEARCH_API = f"{BASE_URL}/search"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "ka-GE,ka;q=0.9,en;q=0.8",
}


@dataclass
class DazogeStorePrice:
    """Price for a product at a specific store from dazoge."""
    store: str
    current_price: float
    original_price: Optional[float] = None
    discount_pct: Optional[int] = None
    in_stock: bool = True


@dataclass
class DazogeProductData:
    """Complete price data for one product from a single source (dazoge)."""
    product_id: str
    name: str
    sku: Optional[str]
    gtin: Optional[str]
    unit: Optional[str]
    low_price: float
    high_price: float
    offer_count: int
    stores: list[DazogeStorePrice]
    last_updated: Optional[str]
    scraped_at: str

    def cheapest_store(self) -> Optional[DazogeStorePrice]:
        if not self.stores:
            return None
        return min(self.stores, key=lambda s: s.current_price)

    def to_dict(self):
        return asdict(self)


class DazogeScraper:
    """Scraper for dazoge.info price data."""

    def __init__(self, delay: float = 0.5):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    def search(self, query: str) -> list[DazogeProductData]:
        """
        Search dazoge.info for products matching query.
        Returns list of DazogeProductData sorted by low_price ascending.
        """
        try:
            resp = self.session.get(
                SEARCH_API,
                params={"q": query},
                timeout=20,
            )
            resp.raise_for_status()
            html = resp.text
        except requests.RequestException as e:
            raise RuntimeError(f"dazoge API request failed: {e}")

        products = self._parse_search_results(html)
        products.sort(key=lambda p: p.low_price)
        return products

    def _parse_search_results(self, html: str) -> list[DazogeProductData]:
        """Parse the search results page HTML."""
        soup = BeautifulSoup(html, "html.parser")
        products: list[DazogeProductData] = []

        # Find product cards — each has schema.org/Product embedded or data attributes
        for card in soup.find_all("div", class_="product-card") or soup.find_all(
            "div", class_="product"
        ):
            # Try JSON-LD first
            product_data = self._parse_json_ld_product(card)
            if product_data:
                products.append(product_data)
                continue

            # Fallback: parse from HTML structure
            product_data = self._parse_html_product(card)
            if product_data:
                products.append(product_data)

        return products

    def _parse_json_ld_product(self, element) -> Optional[DazogeProductData]:
        """Extract Product schema.org from embedded JSON-LD."""
        scripts = element.find_all("script", type="application/ld+json")
        for s in scripts:
            if s.string:
                try:
                    data = json.loads(s.string)
                    if data.get("@type") == "Product":
                        return self._build_product_from_ld(data)
                except json.JSONDecodeError:
                    pass
        return None

    def _build_product_from_ld(self, data: dict) -> DazogeProductData:
        """Build DazogeProductData from JSON-LD Product + AggregateOffer."""
        offers = data.get("offers", {}) or {}
        aggregate = offers.get("@graph", [{}])[0] if isinstance(offers.get("@graph"), list) else {}
        offer = offers if not isinstance(offers.get("@graph"), list) else offers

        low_price = float(aggregate.get("lowPrice", 0) or 0)
        high_price = float(aggregate.get("highPrice", 0) or 0)
        offer_count = int(aggregate.get("offerCount", 0) or 0)

        # Extract stores from the offers
        stores: list[DazogeStorePrice] = []
        for offer in aggregate.get("offers", []) or []:
            if isinstance(offer, dict):
                store_name = offer.get("name", "Unknown Store")
                price = float(offer.get("price", 0) or 0)
                original = float(offer.get("priceBefore", 0) or 0) if offer.get("priceBefore") else None
                discount = None
                if original and original > 0:
                    discount = int(round((original - price) / original * 100))
                in_stock = offer.get("availability") == "https://schema.org/InStock"
                stores.append(
                    DazogeStorePrice(
                        store=store_name,
                        current_price=price,
                        original_price=original,
                        discount_pct=discount,
                        in_stock=in_stock,
                    )
                )

        product_data = DazogeProductData(
            product_id=data.get("sku", data.get("gtin", "")),
            name=data.get("name", ""),
            sku=data.get("sku"),
            gtin=data.get("gtin"),
            unit=data.get("sku") and re.search(r"[\d.]+", data["sku"]).group() or None,
            low_price=low_price,
            high_price=high_price,
            offer_count=offer_count,
            stores=stores,
            last_updated=data.get("dateModified"),
            scraped_at=datetime.now().isoformat(),
        )
        return product_data

    def _parse_html_product(self, element) -> Optional[DazogeProductData]:
        """Fallback HTML parsing if JSON-LD missing."""
        # Minimal fallback — return empty to rely on JSON-LD
        return None

    def search_product_by_url(self, product_url: str) -> Optional[DazogeProductData]:
        """Scrape a single product page by its full URL."""
        if not product_url.startswith("http"):
            product_url = urljoin(BASE_URL, product_url)

        time.sleep(self.delay)
        resp = self.session.get(product_url, timeout=20)
        if resp.status_code != 200:
            return None

        soup = BeautifulSoup(resp.text, "html.parser")
        product_data = self._parse_json_ld_product(soup)
        if product_data:
            return product_data

        # Also try searching via the search page if direct parse fails
        return None