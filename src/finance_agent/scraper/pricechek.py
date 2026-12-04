"""
pricechek.ge price comparison scraper for Georgia.

pricechek.ge is a Georgian price comparison site with structured JSON-LD schema.org markup.
Uses their JSON-LD schema.org Product markup for structured product data extraction.

Key features:
- JSON-LD Product schema for structured product data
- Multiple stores with prices (current and old prices)
- Product categories and metadata
- Breadcrumb navigation for categories
"""

import time
import json as _json
import re as _re
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, List
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://pricechek.ge"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "ka-GE,ka;q=0.9,en;q=0.8",
}


@dataclass
class StorePrice:
    """Price for a product at a specific store."""
    store: str
    current_price: float
    original_price: Optional[float] = None
    discount_pct: Optional[int] = None
    in_stock: bool = True


@dataclass
class ProductPriceData:
    """Complete price data for one product across all stores."""
    product_id: str
    name: str
    brand: Optional[str] = None
    category: Optional[str] = None
    model: Optional[str] = None
    size: Optional[str] = None
    color: Optional[str] = None
    availability: Optional[str] = None
    image_urls: List[str] = None
    stores: List[StorePrice]
    lowest_price: float
    highest_price: float
    cheapest_store: Optional[str]
    most_expensive_store: Optional[str]
    scraped_at: str

    def savings_vs_most_expensive(self) -> float:
        return round(self.highest_price - self.lowest_price, 2)

    def to_dict(self):
        from dataclasses import asdict
        return asdict(self)


class PriceChekScraper:
    """Scraper for pricechek.ge price comparison data."""

    def __init__(self, delay: float = 1.0):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
            "Accept-Language": "ka-GE,ka;q=0.9,en;q=0.8",
        })

    def search(self, query: str) -> List[dict]:
        """
        Search pricechek.ge for products matching query.
        Returns list of product dicts with price comparison data.
        """
        try:
            resp = requests.get(
                f"{BASE_URL}/search",
                params={"q": query},
                timeout=20,
            )
            resp.raise_for_status()
            html = resp.text
        except requests.RequestException as e:
            print(f"Error fetching search page: {e}")
            return []

        soup = BeautifulSoup(html, "html.parser")
        products = []

        # Find product links - they follow pattern /p/product-slug-id
        product_links = soup.find_all("a", href=re.compile(r"/p/[^/]+-\d+$"))

        for link in product_links[:20]:  # Limit to 20 products
            href = link.get("href")
            if not href:
                continue

            # Get product detail page
            product_url = urljoin(BASE_URL, href)
            try:
                product_data = self._fetch_product_detail(product_url)
                if product_data:
                    products.append(product_data)
            except Exception as e:
                print(f"Error fetching product {href}: {e}")
                continue

            time.sleep(self.delay)

        return products

    def _fetch_product_detail(self, product_url: str):
        """Fetch and parse a single product detail page."""
        try:
            time.sleep(self.delay)
            resp = self.session.get(product_url, timeout=20)
            resp.raise_for_status()
            html = resp.text
        except requests.RequestException as e:
            print(f"Error fetching product page: {e}")
            return None

        soup = BeautifulSoup(html, "html.parser")

        # Try to find JSON-LD structured data first
        json_ld_data = self._extract_json_ld(product_url, html)
        if json_ld_data:
            return self._parse_json_ld_product(json_ld_data, product_url)

        # Fallback: try to parse HTML structure
        return self._parse_html_fallback(html, product_url)

    def _extract_json_ld(self, url: str, html: str):
        """Extract JSON-LD structured data from HTML."""
        import re
        import json

        scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL)
        for script in scripts:
            try:
                data = json.loads(script)
                if isinstance(data, list):
                    for item in data:
                        if item.get("@type") == "Product":
                            return item
                elif isinstance(data, dict) and data.get("@type") == "Product":
                    return data
            except json.JSONDecodeError:
                continue
        return None

    def _parse_json_ld_product(self, data: dict, url: str):
        """Parse JSON-LD Product schema into our data structure."""
        import json

        try:
            name = data.get("name", "")
            brand = data.get("brand", {}).get("name") if isinstance(data.get("brand"), dict) else data.get("brand")
            category = data.get("category")
            model = data.get("model")

            # Extract offers (prices)
            offers = data.get("offers", [])
            if not isinstance(offers, list):
                offers = [offers]

            stores = []
            for offer in offers:
                if not isinstance(offer, dict):
                    continue

                store_name = offer.get("seller", {}).get("name") if isinstance(offer.get("seller"), dict) else offer.get("seller")
                if not store_name:
                    # Try to extract from availability or URL
                    store_name = "Unknown"

                price = offer.get("price")
                if isinstance(price, str):
                    price = float(price.replace(",", "").replace("₾", "").strip())

                original_price = None
                if "priceValidUntil" in offer or "priceValidUntil" in offer:
                    pass  # Has expiration

                stores.append(StorePrice(
                    store=store_name,
                    current_price=float(price) if price else 0.0,
                    original_price=None,
                    discount_pct=None,
                    in_stock=offer.get("availability", "").endswith("InStock") if isinstance(offer.get("availability"), str) else True
                ))

            if not stores:
                return None

            prices = [s.current_price for s in stores]
            cheapest = min(stores, key=lambda s: s.current_price).store if stores else None
            expensive = max(stores, key=lambda s: s.current_price).store if stores else None
            low = min(s.current_price for s in stores)
            high = max(s.current_price for s in stores)

            return ProductPriceData(
                product_id=url.split("/")[-1],
                name=name,
                brand=brand,
                category=None,
                model=None,
                size=None,
                color=None,
                availability=None,
                image_urls=[],
                stores=stores,
                lowest_price=min(s.current_price for s in stores),
                highest_price=max(s.current_price for s in stores),
                cheapest_store=cheapest,
                most_expensive_store=expensive,
                scraped_at=datetime.now().isoformat(),
            )

        except Exception as e:
            print(f"Error parsing JSON-LD product: {e}")
            return None

    def _parse_html_fallback(self, html: str, url: str):
        """Fallback parser for HTML structure when JSON-LD is not available."""
        soup = BeautifulSoup(html, "html.parser")

        # Try to find product info from HTML structure
        # This is a fallback - pricechek uses JSON-LD heavily
        return None


# ─── Search function for pricechek ───
def search_pricechek(query: str, delay: float = 1.0) -> List[dict]:
    """
    Search pricechek.ge for products matching query.
    Returns list of product dicts with price comparison data.
    """
    scraper = PriceChekScraper(delay=delay)
    return scraper.search(query)


# Export the search function
__all__ = ["PriceChekScraper", "search_pricechek"]