from __future__ import annotations

from ..config import Config
from ..models import Digest


def deliver_stdout(digest: Digest, cfg: Config) -> str:
    print(digest.markdown())
    return "printed"
