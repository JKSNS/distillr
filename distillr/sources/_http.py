# Fetches go through urllib, so the base install needs no packages

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from ..config import Config


class FetchError(RuntimeError):
    pass


def _open(url: str, cfg: Config) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": cfg.user_agent})
    try:
        with urllib.request.urlopen(req, timeout=cfg.http_timeout) as resp:
            return resp.read()
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
        raise FetchError(f"GET {url} failed: {exc}") from exc


def get_json(url: str, cfg: Config) -> Any:
    return json.loads(_open(url, cfg).decode("utf-8", "replace"))


def get_text(url: str, cfg: Config) -> str:
    return _open(url, cfg).decode("utf-8", "replace")
