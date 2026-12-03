# Hugging Face daily papers, a hand-picked list, with upvotes and comments kept for the ranker

from __future__ import annotations

from ..config import Config
from ..models import Item
from . import register
from ._http import FetchError, get_json

_API = "https://huggingface.co/api/daily_papers"


def fetch(cfg: Config) -> list[Item]:
    try:
        rows = get_json(_API, cfg)
    except FetchError:
        return []
    if not isinstance(rows, list):
        return []

    items: list[Item] = []
    for row in rows[: cfg.max_items_per_source]:
        paper = row.get("paper", {}) if isinstance(row, dict) else {}
        pid = paper.get("id") or row.get("paper", {}).get("id", "")
        title = (paper.get("title") or row.get("title") or "").strip()
        summary = (paper.get("summary") or "").strip()
        if not title or not pid:
            continue
        authors = tuple(a.get("name", "") for a in paper.get("authors", []) if isinstance(a, dict) and a.get("name"))
        items.append(
            Item(
                source="huggingface",
                title=title,
                url=f"https://huggingface.co/papers/{pid}",
                summary=summary,
                authors=authors[:8],
                published=str(row.get("publishedAt", ""))[:10],
                tags=("daily-papers",),
                kind="paper",
                metrics={
                    "upvotes": float(paper.get("upvotes", 0) or 0),
                    "comments": float(row.get("numComments", 0) or 0),
                },
                extra={"arxiv_id": str(pid)},
            )
        )
    return items


register("huggingface", fetch)
