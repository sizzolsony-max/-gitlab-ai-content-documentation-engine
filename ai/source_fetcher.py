"""Safe, opt-in retrieval of official GitLab pages.

Fetched page text is treated as candidate evidence only. It is never promoted to
verified claims automatically; a reviewer must validate each statement.
"""
from __future__ import annotations

import hashlib
import os
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse

import httpx

ALLOWED_HOSTS = {"docs.gitlab.com", "gitlab.com"}
MAX_URLS = 5
MAX_BYTES = 500_000
TIMEOUT_SECONDS = 8.0


class _VisibleText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._hidden = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"script", "style", "noscript", "svg", "nav", "footer"}:
            self._hidden += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"script", "style", "noscript", "svg", "nav", "footer"} and self._hidden:
            self._hidden -= 1

    def handle_data(self, data: str) -> None:
        if not self._hidden and data.strip():
            self.parts.append(data.strip())


def _is_allowed_official_url(value: str) -> bool:
    try:
        parsed = urlparse(value)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or host not in ALLOWED_HOSTS or parsed.username or parsed.password:
            return False
        if parsed.port not in (None, 443):
            return False
        if host == "gitlab.com" and not parsed.path.startswith("/gitlab-org/"):
            return False
        return True
    except ValueError:
        return False


def fetch_official_sources(urls: list[str]) -> list[dict[str, Any]]:
    """Fetch a small allowlisted set of official GitLab pages with strict limits."""
    if os.getenv("ENABLE_LIVE_SOURCE_FETCH", "false").lower() not in {"1", "true", "yes"}:
        return []
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for url in urls[:MAX_URLS]:
        if not isinstance(url, str) or url in seen or not _is_allowed_official_url(url):
            continue
        seen.add(url)
        record: dict[str, Any] = {
            "source_url": url,
            "retrieval_status": "failed",
            "evidence_status": "candidate_unverified",
        }
        try:
            with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False, headers={"User-Agent": "GitLab-Docs-Research-Prototype/1.0"}) as client:
                response = client.get(url)
            if response.status_code != 200:
                record["reason"] = f"HTTP {response.status_code}; redirects and non-200 responses are not followed."
            elif "text/html" not in response.headers.get("content-type", "").lower():
                record["reason"] = "Skipped non-HTML response."
            elif len(response.content) > MAX_BYTES:
                record["reason"] = "Skipped page exceeding the 500 KB response limit."
            else:
                parser = _VisibleText()
                parser.feed(response.text)
                text = re.sub(r"\\s+", " ", " ".join(parser.parts)).strip()
                record.update({
                    "retrieval_status": "fetched",
                    "title": response.url.path.rstrip("/").split("/")[-1] or response.url.host,
                    "snippet": text[:4000],
                    "content_sha256": hashlib.sha256(response.content).hexdigest(),
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                    "evidence_status": "candidate_unverified",
                    "note": "Fetched text is not verified product truth; validate claims against this source before use.",
                })
        except (httpx.HTTPError, ValueError) as exc:
            record["reason"] = type(exc).__name__
        results.append(record)
    return results
