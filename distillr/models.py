# Text copied from a source is trusted and may be quoted; model output never goes into an
# Item. Ranking, selection and claims use no model, so the same items give the same digest

from __future__ import annotations

import hashlib
import textwrap
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class Item:
    source: str
    title: str
    url: str
    # Copied word for word from the source
    summary: str = ""
    authors: tuple[str, ...] = ()
    # ISO 8601 when the source gives a date
    published: str = ""
    tags: tuple[str, ...] = ()
    # paper, project or news
    kind: str = "paper"
    # Upvotes, stars, points and so on
    metrics: dict[str, float] = field(default_factory=dict)
    extra: dict[str, str] = field(default_factory=dict)

    # Same paper from two sources, same uid: the canonical URL, or the title without one
    @property
    def uid(self) -> str:
        basis = _canonical_url(self.url) or self.title.strip().lower()
        return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:16]

    @property
    def clean_summary(self) -> str:
        return " ".join(self.summary.split())

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Claim:
    text: str
    # The source sentence the claim came from, word for word
    support: str


@dataclass
class Digest:
    lead: Item
    claims: list[Claim]
    also: list[Item] = field(default_factory=list)
    # Model-written prose, empty in extractive mode
    narrative: str = ""
    # The optional "how you'd approach it" walkthrough
    solution: str = ""
    series: str = "paper_of_the_day"
    generated_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    backend: str = "extractive"

    # Hashes the lead and claims, not the model text, so runs with the same facts share an id
    @property
    def content_id(self) -> str:
        h = hashlib.sha256()
        h.update(self.lead.uid.encode())
        for c in self.claims:
            h.update(c.text.encode())
        return h.hexdigest()[:12]

    def headline(self) -> str:
        label = _SERIES_LABEL.get(self.series, "Item of the Day")
        return f"{label}: {self.lead.title}"

    def markdown(self) -> str:
        lines: list[str] = [f"# {self.headline()}", ""]
        by = ", ".join(self.lead.authors[:4]) if self.lead.authors else self.lead.source
        lines.append(f"**{by}** | [{_short_url(self.lead.url)}]({self.lead.url})")
        if self.lead.published:
            lines.append(f"*{self.lead.published[:10]}*")
        lines.append("")

        if self.narrative:
            lines += [self.narrative.strip(), ""]

        if self.claims:
            lines.append("## The gist")
            lines.append("")
            for c in self.claims:
                lines.append(f"- {c.text}")
            lines.append("")

        if self.solution:
            lines += ["## How you'd approach it", "", self.solution.strip(), ""]

        if self.also:
            lines.append("## Also worth a look")
            lines.append("")
            for it in self.also:
                lines.append(f"- [{it.title}]({it.url}), {it.source}")
            lines.append("")

        lines.append("---")
        lines.append(f"<sub>distillr | {self.series} | {self.content_id} | {self.generated_at[:10]}</sub>")
        return "\n".join(lines)

    # (kicker, title, bullets) for the card and video renderers
    def card_text(self) -> tuple[str, str, list[str]]:
        kicker = _SERIES_LABEL.get(self.series, "Item of the Day").upper()
        bullets = [textwrap.shorten(c.text, width=110, placeholder="...") for c in self.claims[:4]]
        return kicker, self.lead.title, bullets


_SERIES_LABEL = {
    "paper_of_the_day": "Paper of the Day",
    "project_of_the_day": "Project of the Day",
    "news_of_the_day": "Tech Digest",
}


def _canonical_url(url: str) -> str:
    u = (url or "").strip().lower().rstrip("/")
    for prefix in ("https://", "http://", "www."):
        if u.startswith(prefix):
            u = u[len(prefix) :]
    # arXiv abs/pdf point at the same paper
    u = u.replace("arxiv.org/pdf/", "arxiv.org/abs/")
    if u.endswith(".pdf"):
        u = u[:-4]
    return u


def _short_url(url: str) -> str:
    return _canonical_url(url).split("/")[0] or url


def utcnow() -> datetime:
    return datetime.now(UTC)
