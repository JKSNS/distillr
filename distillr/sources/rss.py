# Any RSS 2.0 or Atom feed listed in rss_feeds, so an IEEE Xplore alert, a journal or a
# blog can be a source without writing code

from __future__ import annotations

import xml.etree.ElementTree as ET

from ..config import Config
from ..models import Item
from . import register
from ._http import FetchError, get_text


def fetch(cfg: Config) -> list[Item]:
    items: list[Item] = []
    for feed_url in cfg.rss_feeds:
        try:
            xml = get_text(feed_url, cfg)
            root = ET.fromstring(xml)
        except (FetchError, ET.ParseError):
            continue
        items.extend(_parse(root, feed_url, cfg))
    return items


def _parse(root: ET.Element, feed_url: str, cfg: Config) -> list[Item]:
    out: list[Item] = []
    # RSS 2.0
    for node in root.iter("item"):
        title = _find(node, "title")
        link = _find(node, "link")
        desc = _find(node, "description")
        pub = _find(node, "pubDate")
        if title and link:
            out.append(_mk(title, link, desc, pub, feed_url))
    # Atom (namespaced)
    atom = "{http://www.w3.org/2005/Atom}"
    for node in root.iter(f"{atom}entry"):
        title = _atom_text(node, f"{atom}title")
        link = _atom_link(node, atom)
        desc = _atom_text(node, f"{atom}summary") or _atom_text(node, f"{atom}content")
        pub = _atom_text(node, f"{atom}updated") or _atom_text(node, f"{atom}published")
        if title and link:
            out.append(_mk(title, link, desc, pub, feed_url))
    return out[: cfg.max_items_per_source]


def _mk(title: str, link: str, desc: str, pub: str, feed_url: str) -> Item:
    host = feed_url.split("//")[-1].split("/")[0]
    return Item(
        source=f"rss:{host}",
        title=title,
        url=link,
        summary=_strip_html(desc),
        published=pub[:10] if pub else "",
        tags=("rss",),
        kind="news",
    )


def _find(node: ET.Element, tag: str) -> str:
    el = node.find(tag)
    return " ".join(el.text.split()) if el is not None and el.text else ""


def _atom_text(node: ET.Element, tag: str) -> str:
    el = node.find(tag)
    return " ".join(el.text.split()) if el is not None and el.text else ""


def _atom_link(node: ET.Element, atom: str) -> str:
    for link in node.findall(f"{atom}link"):
        rel = link.get("rel", "alternate")
        if rel in ("alternate", ""):
            return link.get("href", "")
    first = node.find(f"{atom}link")
    return first.get("href", "") if first is not None else ""


def _strip_html(text: str) -> str:
    import re

    return " ".join(re.sub(r"<[^>]+>", " ", text or "").split())


register("rss", fetch)
