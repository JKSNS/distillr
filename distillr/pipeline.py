# fetch, select, ground, then optional prose. A failing source is recorded and skipped,
# and the digest still builds when no model is reachable

from __future__ import annotations

from dataclasses import dataclass, field

from .config import Config
from .distill import build_claims, write_prose
from .models import Digest, Item
from .select import select_lead
from .sources import get_source


@dataclass
class RunReport:
    per_source: dict[str, int]
    errors: dict[str, str]
    total_items: int
    backend: str
    backend_failures: list[str] = field(default_factory=list)


def collect(cfg: Config) -> tuple[list[Item], RunReport]:
    items: list[Item] = []
    per_source: dict[str, int] = {}
    errors: dict[str, str] = {}
    for name in cfg.sources:
        try:
            fetched = get_source(name)(cfg)
            items.extend(fetched)
            per_source[name] = len(fetched)
        except KeyError as exc:
            errors[name] = str(exc)
        # One broken source shouldn't stop the run
        except Exception as exc:
            errors[name] = f"{type(exc).__name__}: {exc}"
            per_source[name] = 0
    report = RunReport(per_source, errors, len(items), cfg.backend)
    return items, report


# with_report=True returns (digest, RunReport) for the CLI status line and tests
def build_digest(cfg: Config, with_report: bool = False):
    items, report = collect(cfg)
    lead, also = select_lead(items, cfg)
    if lead is None:
        raise NoContent("no items matched, check your sources and network")

    claims = build_claims(lead)
    backend, narrative, solution, failures = write_prose(lead, claims, cfg)
    report.backend = backend.name
    report.backend_failures = failures

    digest = Digest(
        lead=lead,
        claims=claims,
        also=also,
        narrative=narrative,
        solution=solution,
        series=cfg.series,
        backend=backend.name,
    )
    return (digest, report) if with_report else digest


class NoContent(RuntimeError):
    pass
