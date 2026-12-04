"""Georgian Bank Cashback Tracker - Scraper for bank offers."""

import re
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional
import requests
from bs4 import BeautifulSoup


@dataclass
class CashbackOffer:
    """Cashback offer from a Georgian bank."""
    bank: str
    brand: str
    cashback_pct: float
    max_cashback: Optional[float] = None
    card_type: str = "WM SOLO"
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: str = ""
    url: str = ""
    scraped_at: str = ""

    def to_dict(self):
        return asdict(self)

    def is_active(self) -> bool:
        """Check if offer is currently active."""
        if not self.end_date:
            return True
        try:
            end = datetime.strptime(self.end_date, "%d.%m.%Y")
            return datetime.now() <= end
        except:
            return True


@dataclass
class BankConfig:
    """Configuration for a bank's offers page."""
    name: str
    url: str
    css_selector: str
    price_selector: str
    brand_selector: str
    date_selector: str


# Known bank offer pages
BANK_CONFIGS = {
    "bankofgeorgia": BankConfig(
        name="Bank of Georgia",
        url="https://bankofgeorgia.ge/ka/offers-hub/main",
        css_selector=".offer-item, .offer-card",
        price_selector=".cashback-value, .discount",
        brand_selector=".brand-name, .partner",
        date_selector=".date-range, .validity",
    ),
    "tbc": BankConfig(
        name="TBC Bank",
        url="https://www.tbcbank.ge/ka/offers/all-offers",
        css_selector=".offer-card, .promo-card",
        price_selector=".cashback, .discount",
        brand_selector=".merchant, .brand",
        date_selector=".period, .dates",
    ),
}


class CashbackScraper:
    """Scraper for Georgian bank cashback offers."""

    def __init__(self, delay: float = 1.0):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
            "Accept-Language": "ka-GE,ka;q=0.9,en;q=0.8",
        })

    def fetch_page(self, url: str) -> str:
        """Fetch a page with polite delay."""
        import time
        time.sleep(self.delay)
        resp = self.session.get(url, timeout=30)
        resp.raise_for_status()
        return resp.text

    def parse_offers(self, html: str, bank_name: str) -> list[CashbackOffer]:
        """Parse offers from HTML."""
        soup = BeautifulSoup(html, "html.parser")
        offers = []

        # Find all offer-like elements
        offer_elements = soup.find_all(class_=re.compile(r"offer|promo|cashback"))

        for elem in offer_elements:
            try:
                # Extract brand name
                brand = elem.get_text(strip=True)[:100]

                # Extract cashback percentage
                text = elem.get_text(" ", strip=True)
                pct_match = re.search(r"(\d+)%", text)
                cashback_pct = float(pct_match.group(1)) if pct_match else 0.0

                # Extract max cashback
                max_match = re.search(r"max\s*(\d+)", text, re.I)
                max_cashback = float(max_match.group(1)) if max_match else None

                # Extract dates
                date_match = re.search(r"(\d{1,2}[./]\d{1,2}[./]\d{2,4})", text)
                start_date = date_match.group(1) if date_match else None

                if cashback_pct > 0:
                    offers.append(CashbackOffer(
                        bank=bank_name,
                        brand=brand,
                        cashback_pct=cashback_pct,
                        max_cashback=max_cashback,
                        start_date=start_date,
                        scraped_at=datetime.now().isoformat(),
                    ))
            except Exception:
                continue

        return offers


def demo():
    """Quick demo."""
    scraper = CashbackScraper(delay=1.0)
    # Note: This is a simplified demo - real scraping would need proper selectors
    print("Cashback scraper ready")
    print("Bank configs:", list(BANK_CONFIGS.keys()))


if __name__ == "__main__":
    demo()