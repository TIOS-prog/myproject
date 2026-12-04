"""Web search tool for Homelander using a local SearXNG instance.

Searches the web when Georgian price scrapers (gamige, pricechek, dazoge)
return no results, or when the question needs general financial info.

Design contract:
- Never leaks infrastructure errors to the user.
- Returns empty list / empty formatted string on any failure.
- Server logs contain the real diagnostic (connection refused, timeout, etc.).
- All output is JSON-free plain text suitable for LLM context.

Run your own SearXNG (zero API keys, zero rate limits):
    docker run -d --name searxng -p 8080:8080 searxng/searxng:latest
"""

from __future__ import annotations

import logging
import re as _re
from typing import Optional

import requests

logger = logging.getLogger("homelander.searxng")

# Default: same machine as Homelander. Override via env var SEARXNG_URL if needed.
_SEARXNG_URL = "http://localhost:8080/search"
TIMEOUT_SECONDS = 10


def set_searxng_url(url: str):
    """Set the SearXNG base URL at runtime (called from admin settings)."""
    global _SEARXNG_URL
    _SEARXNG_URL = url.rstrip("/") + "/search" if not url.endswith("/search") else url


def get_searxng_url() -> str:
    """Get current SearXNG URL."""
    return _SEARXNG_URL


def searxng_search(
    query: str,
    engines: Optional[list[str]] = None,
    max_results: int = 8,
) -> list[dict]:
    """
    Search the web via a local SearXNG instance.

    Returns a list of dicts: [{title, url, content, engine}]
    Returns [] on any failure (connection refused, timeout, bad JSON, etc.).
    """
    try:
        params: dict = {"q": query, "format": "json", "safesearch": 1}
        if engines:
            params["engines"] = ",".join(engines)

        resp = requests.get(
            _SEARXNG_URL,
            params=params,
            timeout=TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        data = resp.json()

    except requests.RequestException as e:
        logger.warning("searxng unavailable: %s", str(e)[:120])
        return []
    except ValueError:
        logger.warning("searxng returned non-JSON response")
        return []

    results: list[dict] = []
    for item in (data.get("results") or [])[:max_results]:
        title = _re.sub(r"\s+", " ", str(item.get("title", ""))).strip() or "Untitled"
        url = str(item.get("url", "")).strip()
        content = _re.sub(r"\s+", " ", str(item.get("content", ""))).strip()[:300]
        engine = str(item.get("engine", "")).strip()
        if title or url:
            results.append(
                {
                    "title": title,
                    "url": url,
                    "content": content,
                    "engine": engine,
                }
            )

    logger.info("searxng: %d results for query '%s'", len(results), query[:60])
    return results


def format_search_results(results: list[dict], query: str) -> str:
    """Format SearXNG results as plain text for LLM context.

    Returns empty string if results is empty.
    """
    if not results:
        return ""

    lines = [f"\n\n[TOOL RESULT: web search — {len(results)} results]\nQuery: {query}\n"]
    for i, r in enumerate(results, 1):
        engine_tag = f" [{r['engine']}]" if r["engine"] else ""
        lines.append(f"{i}. {r['title']}{engine_tag}\n   {r['content']}\n   Source: {r['url']}\n")
    return "\n".join(lines)


def run_searxng_search_tool(user_prompt: str) -> str:
    """
    Agent-loop tool: search the web for product prices or financial info.

    Mirrors run_price_search_tool return style:
      - formatted results string when found
      - "[...no results...]" when nothing found
      - "[...error...]" when unreachable
    """
    try:
        results = searxng_search(user_prompt)
    except Exception as e:  # pragma: no cover — defensive
        return f"\n\n[TOOL RESULT: web search error — {str(e)[:80]}]\n"

    if results:
        return format_search_results(results, user_prompt)

    return "\n\n[TOOL RESULT: web search - no results found]\n"


__all__ = ["searxng_search", "format_search_results", "run_searxng_search_tool"]
