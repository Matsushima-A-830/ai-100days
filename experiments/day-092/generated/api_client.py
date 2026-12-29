"""Client for Hugging Face Daily Papers (public API, no authentication)."""
from __future__ import annotations

import json
import sys
import time

import requests

API_URL = "https://huggingface.co/api/daily_papers"
PAGE_SIZE = 100  # the API refuses more
MAX_PAGES = 20
DELAY = 1.0  # seconds between two requests

session = requests.Session()
session.headers["User-Agent"] = "api-client/1.0"
_last_request = 0.0


def _get(params: dict) -> list[dict]:
    """GET the endpoint, paced; raise on any HTTP error or unexpected body."""
    global _last_request
    time.sleep(max(0.0, _last_request + DELAY - time.monotonic()))
    response = session.get(API_URL, params=params, timeout=30)
    _last_request = time.monotonic()
    if response.status_code == 429:
        raise RuntimeError(
            f"429 rate limited (Retry-After: {response.headers.get('Retry-After')}, "
            f"RateLimit: {response.headers.get('RateLimit')}); try again later"
        )
    if not response.ok:
        raise RuntimeError(f"HTTP {response.status_code}: {response.text[:300]}")
    data = response.json()
    if not isinstance(data, list):
        raise RuntimeError("unexpected response: not a list")
    return data


def get_latest_date() -> str:
    """Newest day (YYYY-MM-DD) that has Daily Papers, which /papers shows."""
    dates = [
        item["paper"]["submittedOnDailyAt"][:10]
        for item in _get({"limit": PAGE_SIZE})
        if item.get("paper", {}).get("submittedOnDailyAt")
    ]
    if not dates:
        raise RuntimeError("no dated papers in the API response")
    return max(dates)


def get_daily_papers(date: str | None = None) -> list[dict]:
    """All papers of one day, in the API's order (most upvoted first).

    Args:
        date: "YYYY-MM-DD"; defaults to the newest day with papers.
    """
    date = date or get_latest_date()
    papers: dict[str, dict] = {}
    unreadable = 0
    for page in range(MAX_PAGES):
        batch = _get({"date": date, "limit": PAGE_SIZE, "p": page})
        for item in batch:
            paper = item.get("paper") or {}
            paper_id = paper.get("id")
            row = {
                "id": paper_id,
                "title": " ".join((item.get("title") or paper.get("title") or "").split()),
                "upvotes": paper.get("upvotes"),
                "date": (paper.get("submittedOnDailyAt") or "")[:10] or None,
                "url": f"https://huggingface.co/papers/{paper_id}" if paper_id else None,
            }
            if not paper_id or not row["title"] or row["upvotes"] is None:
                unreadable += 1
            papers.setdefault(paper_id or f"unknown-{unreadable}", row)
        if len(batch) < PAGE_SIZE:
            break
    else:
        raise RuntimeError(f"still full after {MAX_PAGES} pages; list is incomplete")
    if unreadable:
        print(f"warning: {unreadable} item(s) with missing fields", file=sys.stderr)
    print(f"{len(papers)} papers for {date}", file=sys.stderr)
    return list(papers.values())


if __name__ == "__main__":
    try:
        result = get_daily_papers()
    except (requests.RequestException, RuntimeError, ValueError) as error:
        sys.exit(f"error: {error}")
    print(json.dumps(result[:5], indent=2, ensure_ascii=False))
