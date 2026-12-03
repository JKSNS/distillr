# Stands in for GitHub trending: repos created in the last week, most stars first, from the
# public search API. A token in the environment only raises the rate limit

from __future__ import annotations

import os
from datetime import timedelta

from ..config import Config
from ..models import Item, utcnow
from . import register
from ._http import FetchError, get_json

_API = "https://api.github.com/search/repositories"


def fetch(cfg: Config) -> list[Item]:
    since = (utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
    q = f"created:>{since} stars:>10"
    if cfg.github_language:
        q += f" language:{cfg.github_language}"
    url = f"{_API}?q={q.replace(' ', '+')}&sort=stars&order=desc&per_page={cfg.max_items_per_source}"

    # The shared helper can't add headers, so a token needs its own request
    token = os.environ.get("GITHUB_TOKEN", "")
    try:
        data = _get_json_auth(url, cfg, token)
    except FetchError:
        return []

    items: list[Item] = []
    for repo in data.get("items", []):
        name = repo.get("full_name", "")
        if not name:
            continue
        desc = (repo.get("description") or "").strip()
        readme_hint = f"{name}. {desc}".strip()
        items.append(
            Item(
                source="github",
                title=name,
                url=repo.get("html_url", ""),
                summary=readme_hint,
                authors=(repo.get("owner", {}).get("login", ""),),
                published=str(repo.get("created_at", ""))[:10],
                tags=tuple(repo.get("topics", []))[:6] or ((repo.get("language") or "",)),
                kind="project",
                metrics={
                    "stars": float(repo.get("stargazers_count", 0) or 0),
                    "forks": float(repo.get("forks_count", 0) or 0),
                },
            )
        )
    return items


def _get_json_auth(url: str, cfg: Config, token: str):
    if not token:
        return get_json(url, cfg)
    import json
    import urllib.request

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": cfg.user_agent,
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(req, timeout=cfg.http_timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


register("github", fetch)
