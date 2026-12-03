# Picks the lead and orders the rest with no model, so the same items always rank the
# same way. The score mixes engagement, log-scaled so one viral post can't swamp the
# rest, with topic fit and freshness, each from 0 to 1

from __future__ import annotations

import math
from datetime import date

from .config import Config
from .models import Item

_KIND_FOR_SERIES = {
    "paper_of_the_day": {"paper"},
    "project_of_the_day": {"project"},
    "news_of_the_day": {"paper", "project", "news"},
}


def dedupe(items: list[Item]) -> list[Item]:
    seen: dict[str, Item] = {}
    for it in items:
        cur = seen.get(it.uid)
        if cur is None or _engagement(it) > _engagement(cur):
            seen[it.uid] = it
    return list(seen.values())


def rank(items: list[Item], cfg: Config) -> list[Item]:
    wanted = _KIND_FOR_SERIES.get(cfg.series, {"paper", "project", "news"})
    pool = [it for it in dedupe(items) if it.kind in wanted]
    if not pool:
        # Nothing of the wanted kind, so rank everything instead of returning nothing
        pool = dedupe(items)
    max_eng = max((_engagement(it) for it in pool), default=1.0) or 1.0
    scored = sorted(
        pool,
        key=lambda it: _score(it, cfg, max_eng),
        reverse=True,
    )
    return scored


def select_lead(items: list[Item], cfg: Config) -> tuple[Item | None, list[Item]]:
    ranked = rank(items, cfg)
    if not ranked:
        return None, []
    lead = ranked[0]
    also = ranked[1 : 1 + cfg.also_count]
    return lead, also


def _score(it: Item, cfg: Config, max_eng: float) -> float:
    eng = math.log1p(_engagement(it)) / math.log1p(max_eng) if max_eng > 0 else 0.0
    fit = _topic_fit(it, cfg.topics)
    fresh = _freshness(it)
    # Topic fit matters a lot in a personal digest, and engagement keeps it from
    # leading with work nobody else has looked at
    return 0.45 * eng + 0.35 * fit + 0.20 * fresh


def _engagement(it: Item) -> float:
    m = it.metrics
    return float(m.get("upvotes", 0) * 3 + m.get("points", 0) * 1 + m.get("stars", 0) * 0.5 + m.get("comments", 0) * 1)


def _topic_fit(it: Item, topics: tuple[str, ...]) -> float:
    if not topics:
        return 0.0
    hay = f"{it.title} {it.clean_summary} {' '.join(it.tags)}".lower()
    hits = sum(1 for t in topics if t.lower() in hay)
    return min(1.0, hits / max(1, min(len(topics), 4)))


def _freshness(it: Item) -> float:
    if not it.published:
        return 0.3
    try:
        d = date.fromisoformat(it.published[:10])
    except ValueError:
        return 0.3
    age_days = (date.today() - d).days
    if age_days <= 0:
        return 1.0
    # Half-life of about three and a half days
    return math.exp(-age_days / 5.0)
