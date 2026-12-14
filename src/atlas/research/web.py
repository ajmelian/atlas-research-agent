"""Web research primitives: search, webpage extraction and Wikipedia."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

import httpx
from bs4 import BeautifulSoup

from ..security.redaction import redact_text
from ..security.url_guard import FetchResult, URLSecurityError, safe_get, validate_url

SearchFn = Callable[[str, int], list[dict[str, str]]]

_TEXT_TYPES = {
    "text/html",
    "application/xhtml+xml",
    "text/plain",
    "text/markdown",
    "application/json",
    "application/xml",
    "text/xml",
}


def ddgs_search(query: str, max_results: int) -> list[dict[str, str]]:
    """Default free web search provider (DuckDuckGo via ddgs)."""

    from ddgs import DDGS

    raw = DDGS().text(query, max_results=max_results)
    results: list[dict[str, str]] = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        results.append(
            {
                "title": str(item.get("title", "")),
                "url": str(item.get("href") or item.get("url") or ""),
                "snippet": str(item.get("body") or item.get("snippet") or ""),
            }
        )
    return results


def run_search(query: str, max_results: int, provider: str, search_fn: SearchFn | None = None) -> list[dict[str, str]]:
    fn = search_fn or ddgs_search
    results = fn(query, max_results)
    cleaned: list[dict[str, str]] = []
    for item in results[:max_results]:
        cleaned.append(
            {
                "title": redact_text(str(item.get("title", ""))),
                "url": str(item.get("url", "")),
                "snippet": redact_text(str(item.get("snippet", ""))),
            }
        )
    return cleaned


def extract_readable_text(html: str, *, max_chars: int = 20000) -> tuple[str, str, bool]:
    """Return (title, text, truncated) from HTML or plain text."""

    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    for tag in soup(["script", "style", "noscript", "template", "svg", "canvas"]):
        tag.decompose()
    raw_text = soup.get_text("\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw_text.splitlines()]
    text = "\n".join(line for line in lines if line)
    truncated = len(text) > max_chars
    return title, text[:max_chars], truncated


def fetch_webpage(
    client: httpx.Client,
    url: str,
    *,
    max_bytes: int,
    max_chars: int,
    timeout: float = 15.0,
    resolver: Any = None,
) -> dict[str, Any]:
    result: FetchResult = safe_get(client, url, max_bytes=max_bytes, timeout=timeout, resolver=resolver)
    if result.status_code >= 400:
        raise ValueError(f"HTTP {result.status_code} al recuperar la página")
    if result.content_type and result.content_type not in _TEXT_TYPES:
        raise ValueError(f"Tipo de contenido no soportado para extracción de texto: {result.content_type}")
    if result.content_type in {"application/json", "application/xml", "text/xml", "text/plain", "text/markdown"}:
        text = result.content.decode("utf-8", errors="replace")
        title = ""
        truncated = len(text) > max_chars or result.truncated
        text = text[:max_chars]
    else:
        title, text, truncated_html = extract_readable_text(
            result.content.decode("utf-8", errors="replace"), max_chars=max_chars
        )
        truncated = truncated_html or result.truncated
    return {
        "url": result.url,
        "title": title,
        "text": text,
        "truncated": truncated,
        "content_type": result.content_type,
    }


def wikipedia_search(
    query: str,
    *,
    lang: str = "en",
    max_results: int = 5,
    timeout: float = 15.0,
    transport: httpx.BaseTransport | None = None,
) -> list[dict[str, str]]:
    """Search Wikipedia via the public MediaWiki API (no API key required)."""

    lang_code = re.sub(r"[^a-z-]", "", lang.lower()) or "en"
    base = f"https://{lang_code}.wikipedia.org"
    with httpx.Client(base_url=base, timeout=timeout, transport=transport, follow_redirects=True) as client:
        search_response = client.get(
            "/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": max_results,
                "format": "json",
                "utf8": 1,
            },
            headers={"User-Agent": "atlas-research-agent/0.1"},
        )
        search_response.raise_for_status()
        payload = search_response.json()
        hits = payload.get("query", {}).get("search", []) if isinstance(payload, dict) else []
        titles = [str(hit.get("title", "")) for hit in hits if isinstance(hit, dict) and hit.get("title")]
        titles = titles[:max_results]
        results: list[dict[str, str]] = []
        for title in titles:
            page_response = client.get(
                "/w/api.php",
                params={
                    "action": "query",
                    "prop": "extracts|info",
                    "inprop": "url",
                    "exintro": 1,
                    "explaintext": 1,
                    "exchars": 1500,
                    "titles": title,
                    "format": "json",
                    "utf8": 1,
                },
                headers={"User-Agent": "atlas-research-agent/0.1"},
            )
            page_response.raise_for_status()
            page_payload = page_response.json()
            pages = page_payload.get("query", {}).get("pages", {}) if isinstance(page_payload, dict) else {}
            for page in pages.values() if isinstance(pages, dict) else []:
                if isinstance(page, dict):
                    results.append(
                        {
                            "title": str(page.get("title", title)),
                            "summary": str(page.get("extract", "")),
                            "url": str(page.get("fullurl", f"{base}/wiki/{title.replace(' ', '_')}")),
                        }
                    )
        return results


def wikipedia_results_text(query: str, results: list[dict[str, str]]) -> str:
    lines = [f"Wikipedia results for: {query}"]
    if not results:
        lines.append("No results found.")
    for index, item in enumerate(results, start=1):
        lines.append(f"{index}. {item['title']}\nURL: {item['url']}\n{item['summary']}")
    return "\n\n".join(lines)


__all__ = [
    "URLSecurityError",
    "ddgs_search",
    "extract_readable_text",
    "fetch_webpage",
    "run_search",
    "wikipedia_results_text",
    "wikipedia_search",
    "validate_url",
]
