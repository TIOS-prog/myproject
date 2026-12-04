"""Simple RAG module for Homelander — retrieves relevant financial web pages via Wikipedia API."""

import re
from dataclasses import dataclass
from typing import Optional

import requests


HEADERS = {
    "User-Agent": "Homelander/1.0 (Tbilisi Household Finance Agent; student project)",
    "Accept-Language": "en,ka;q=0.9",
}

WIKI_API_BASE = "https://en.wikipedia.org/api/rest_v1/page/summary/"


@dataclass
class RetrievedChunk:
    """One retrieved web resource with text and source."""
    title: str
    text: str
    url: str
    source: str

    def to_context_string(self) -> str:
        return f"[SOURCE: {self.title} — {self.source}] {self.text}"


class WebRAG:
    """Retrieve financial context from the web (Wikipedia free API)."""

    def __init__(self, max_chunks: int = 3):
        self.max_chunks = max_chunks

    def search_topics(self, query: str) -> list[RetrievedChunk]:
        """
        Map user query to relevant Wikipedia pages and fetch summaries.
        Returns list of RetrievedChunk.
        """
        topic_map = {
            "interest": "Interest_rate",
            "saving": "Savings_account",
            "deposit": "Time_deposit",
            "inflation": "Inflation",
            "bank": "National_Bank_of_Georgia",
            " currency": "Georgian_lari",
            "georgian": "Economy_of_Georgia",
            "loan": "Loan",
            "credit": "Credit_(finance)",
            "mortgage": "Mortgage_loan",
            "exchange": "Exchange_rate",
            "investment": "Investment",
        }

        matched: list[RetrievedChunk] = []
        query_lower = query.lower()

        for keyword, page_title in topic_map.items():
            if keyword in query_lower:
                chunk = self._fetch_summary(page_title)
                if chunk and chunk not in matched:
                    matched.append(chunk)

        # Always include Georgia economy context
        geo_ctx = self._fetch_summary("Economy_of_Georgia")
        if geo_ctx and geo_ctx not in matched:
            matched.append(geo_ctx)

        return matched[: self.max_chunks]

    def _fetch_summary(self, page_title: str) -> Optional[RetrievedChunk]:
        """Fetch a Wikipedia summary page."""
        url = f"{WIKI_API_BASE}{page_title}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                title = data.get("title", page_title)
                extract = data.get("extract", "")
                content_url = data.get("content_urls", {}).get("desktop", {}).get("page", "")
                return RetrievedChunk(
                    title=title,
                    text=extract[:1500] if extract else "",
                    url=content_url,
                    source=f"Wikipedia — {title}",
                )
        except Exception:
            return None
        return None


def demo():
    """Quick demo."""
    rag = WebRAG(max_chunks=3)
    for q in ["interest rates in Georgia", "savings account"]:
        print(f"=== Query: {q} ===")
        chunks = rag.search_topics(q)
        for c in chunks:
            print(f"- {c.title}")
            print(f"  {c.text[:150]}...")
            print()


if __name__ == "__main__":
    demo()