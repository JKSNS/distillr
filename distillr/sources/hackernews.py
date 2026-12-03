# Hacker News front-page stories, with points, from the Algolia search API with no key

from __future__ import annotations

from ..config import Config
from ..models import Item
from . import register
from ._http import FetchError, get_json

_API = "https://hn.algolia.com/api/v1/search"


def fetch(cfg: Config) -> list[Item]:
    # Take the whole front page and leave topics to the ranker. Filtering by date and
    # points here returned nothing on days when new stories hadn't picked up points yet
    n = cfg.max_items_per_source
    url = f"{_API}?tags=front_page&hitsPerPage={n}"
    try:
        data = get_json(url, cfg)
    except FetchError:
        return []
    hits = data.get("hits", [])
    if not hits:
        # No front page, so fall back to popular recent stories
        try:
            data = get_json(f"{_API}?tags=story&numericFilters=points>20&hitsPerPage={n}", cfg)
            hits = data.get("hits", [])
        except FetchError:
            hits = []

    items: list[Item] = []
    for hit in hits:
        title = (hit.get("title") or hit.get("story_title") or "").strip()
        url_out = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
        if not title:
            continue
        items.append(
            Item(
                source="hackernews",
                title=title,
                url=url_out,
                summary=(hit.get("story_text") or "").strip(),
                authors=(hit.get("author", ""),) if hit.get("author") else (),
                published=str(hit.get("created_at", ""))[:10],
                tags=tuple(hit.get("_tags", []))[:4],
                kind="news",
                metrics={
                    "points": float(hit.get("points", 0) or 0),
                    "comments": float(hit.get("num_comments", 0) or 0),
                },
                extra={"discussion": f"https://news.ycombinator.com/item?id={hit.get('objectID')}"},
            )
        )
    return items


register("hackernews", fetch)
