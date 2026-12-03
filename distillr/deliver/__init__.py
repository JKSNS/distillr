# Sends the finished digest to stdout, a file, Discord or any mix of them. distillr
# posts for you to read and approve; it doesn't publish anything on your behalf

from __future__ import annotations

from ..config import Config
from ..models import Digest
from .discord import deliver_discord
from .file import deliver_file
from .stdout import deliver_stdout

_CHANNELS = {
    "stdout": deliver_stdout,
    "file": deliver_file,
    "discord": deliver_discord,
}


# Runs every configured channel and returns one result string per channel
def deliver(digest: Digest, cfg: Config) -> dict[str, str]:
    results: dict[str, str] = {}
    for name in cfg.deliver:
        fn = _CHANNELS.get(name)
        if fn is None:
            results[name] = f"unknown channel {name!r}"
            continue
        # A failed channel is reported, and the other channels still run
        try:
            results[name] = fn(digest, cfg)
        except Exception as exc:
            results[name] = f"error: {type(exc).__name__}: {exc}"
    return results


__all__ = ["deliver"]
