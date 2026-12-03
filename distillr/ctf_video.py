# One CTF challenge as a reel: the target, each step, the takeaway and the flag. The
# shipped specs are classic teaching challenges and don't target any real system

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import reel_base as rb


@dataclass
class Step:
    title: str
    body: str
    code: str = ""


@dataclass
class CtfSpec:
    name: str
    category: str
    scenario: str
    # Step objects, or dicts with the same keys
    steps: list
    flag: str
    takeaway: str
    difficulty: str = "Easy"
    voice: str = "en-US-AriaNeural"
    rate: str = "+6%"
    # Optional lines keyed intro, setup, step0 to stepN, flag and outro
    narration: dict = field(default_factory=dict)

    def __post_init__(self):
        self.steps = [s if isinstance(s, Step) else Step(**s) for s in self.steps]

    @classmethod
    def from_json(cls, path) -> "CtfSpec":
        raw = json.loads(Path(path).read_text())
        return cls(**{k: v for k, v in raw.items() if k in cls.__dataclass_fields__})


def _clips(spec: CtfSpec) -> list[rb.Clip]:
    n = spec.narration
    clips = [
        rb.Clip(
            lambda o: rb.title_card(
                o, "CTF SOLVE OF THE DAY", spec.name, [f"{spec.category}   |   {spec.difficulty}"]
            ),
            n.get("intro", f"CTF solve of the day. {spec.name}."),
        ),
        rb.Clip(
            lambda o: rb.section_card(o, "THE TARGET", spec.scenario), n.get("setup", spec.scenario)
        ),
    ]
    for i, st in enumerate(spec.steps):
        clips.append(
            rb.Clip(
                (lambda s: lambda o: rb.terminal_card(o, s.title.upper(), s.body, s.code))(st),
                n.get(f"step{i}", st.body),
                z_to=1.03,
            )
        )
    # the defensive lesson first, then end on the flag reveal as the finale
    clips.append(
        rb.Clip(
            lambda o: rb.section_card(o, "TAKEAWAY", spec.takeaway), n.get("outro", spec.takeaway)
        )
    )
    clips.append(
        rb.Clip(
            lambda o: rb.big_card(o, "FLAG", spec.flag), n.get("flag", "And there is the flag.")
        )
    )
    return clips


def render_ctf_reel(spec: CtfSpec, out_path: str, work: str | None = None) -> str:
    return rb.build_reel(
        _clips(spec),
        out_path,
        voice=spec.voice,
        rate=spec.rate,
        work=work or f"out/ctf_{_slug(spec.name)}",
    )


def render_from_json(path, out_path: str, work: str | None = None) -> str:
    return render_ctf_reel(CtfSpec.from_json(path), out_path, work=work)


def _slug(s: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in s.lower())[:40]
