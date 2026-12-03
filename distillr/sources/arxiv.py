# The newest arXiv submissions in the configured categories, from the Atom API with no key

from __future__ import annotations

import xml.etree.ElementTree as ET
from urllib.parse import quote

from ..config import Config
from ..models import Item
from . import register
from ._http import FetchError, get_text

_API = "http://export.arxiv.org/api/query"
_NS = {"a": "http://www.w3.org/2005/Atom"}


def fetch(cfg: Config) -> list[Item]:
    cats = cfg.arxiv_categories or ("cs.AI",)
    search = "+OR+".join(f"cat:{quote(c)}" for c in cats)
    url = (
        f"{_API}?search_query={search}&sortBy=submittedDate&sortOrder=descending&max_results={cfg.max_items_per_source}"
    )
    try:
        xml = get_text(url, cfg)
    except FetchError:
        return []
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return []

    items: list[Item] = []
    for entry in root.findall("a:entry", _NS):
        title = _text(entry.find("a:title", _NS))
        summary = _text(entry.find("a:summary", _NS))
        abs_url = _text(entry.find("a:id", _NS))
        published = _text(entry.find("a:published", _NS))
        authors = tuple(_text(a.find("a:name", _NS)) for a in entry.findall("a:author", _NS))
        tags = tuple(c.get("term", "") for c in entry.findall("a:category", _NS) if c.get("term"))
        if not title or not abs_url:
            continue
        items.append(
            Item(
                source="arxiv",
                title=title,
                url=abs_url,
                summary=summary,
                authors=authors[:8],
                published=published,
                tags=tags,
                kind="paper",
            )
        )
    return items


def _text(node) -> str:
    return " ".join(node.text.split()) if node is not None and node.text else ""


register("arxiv", fetch)
