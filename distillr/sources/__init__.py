# Each source is a fetch(cfg) -> list[Item] function registered by name. To add one,
# write that function and call register("name", fetch)

from __future__ import annotations

from collections.abc import Callable

from ..config import Config
from ..models import Item

_REGISTRY: dict[str, Callable[[Config], list[Item]]] = {}


def register(name: str, fn: Callable[[Config], list[Item]]) -> None:
    _REGISTRY[name] = fn


def get_source(name: str) -> Callable[[Config], list[Item]]:
    if name not in _REGISTRY:
        raise KeyError(f"unknown source {name!r}; known: {', '.join(sorted(_REGISTRY))}")
    return _REGISTRY[name]


def available() -> list[str]:
    return sorted(_REGISTRY)


# Importing the built-in sources registers them
from . import arxiv, github, hackernews, huggingface, rss  # noqa: E402,F401
