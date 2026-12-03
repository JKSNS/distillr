# grounding builds the claims with no model, each a sentence lifted from the source,
# and backends can add prose on top that's written only from those claims

from __future__ import annotations

from .backends import BackendError, get_backend, resolve_backend, write_prose
from .grounding import build_claims

__all__ = ["BackendError", "build_claims", "get_backend", "resolve_backend", "write_prose"]
