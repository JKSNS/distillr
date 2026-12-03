# One coding problem as a reel: the problem, the idea, the code, the complexity and a
# verdict. You write the spec yourself, so the reel says exactly what you wrote

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import reel_base as rb


@dataclass
class SolveSpec:
    title: str
    problem: str
    # One-line headline for the approach card
    insight: str
    approach: list[str]
    code: str
    # Like "O(n) time, O(1) space"
    complexity: str
    verdict: str
    difficulty: str = "Medium"
    source: str = ""
    language: str = "python"
    filename: str = "solution.py"
    # Like "down from O(n squared)"
    complexity_note: str = ""
    voice: str = "en-US-AvaNeural"
    rate: str = "+6%"
    # Optional lines keyed intro, problem, approach, code, complexity and outro
    narration: dict = field(default_factory=dict)

    @classmethod
    def from_json(cls, path) -> "SolveSpec":
        raw = json.loads(Path(path).read_text())
        return cls(**{k: v for k, v in raw.items() if k in cls.__dataclass_fields__})


def _clips(spec: SolveSpec) -> list[rb.Clip]:
    n = spec.narration
    sub = [f"{spec.difficulty}" + (f"   |   {spec.source}" if spec.source else "")]
    return [
        rb.Clip(
            lambda o: rb.title_card(
                o, "SOLVE OF THE DAY", spec.title, sub, footer_right=spec.language
            ),
            n.get("intro", f"Solve of the day. {spec.title}."),
        ),
        rb.Clip(
            lambda o: rb.section_card(o, "THE PROBLEM", spec.problem),
            n.get("problem", spec.problem),
        ),
        rb.Clip(
            lambda o: rb.section_card(o, "THE IDEA", spec.insight, spec.approach),
            n.get("approach", spec.insight),
        ),
        rb.Clip(
            lambda o: rb.code_card(o, "THE CODE", spec.filename, spec.code),
            n.get("code", "Here is the code."),
            z_to=1.03,
        ),
        rb.Clip(
            lambda o: rb.big_card(o, "COMPLEXITY", spec.complexity, spec.complexity_note),
            n.get("complexity", spec.complexity),
        ),
        rb.Clip(lambda o: rb.big_card(o, "VERDICT", spec.verdict), n.get("outro", spec.verdict)),
    ]


def render_solve_reel(spec: SolveSpec, out_path: str, work: str | None = None) -> str:
    return rb.build_reel(
        _clips(spec),
        out_path,
        voice=spec.voice,
        rate=spec.rate,
        work=work or f"out/solve_{_slug(spec.title)}",
    )


def render_from_json(path, out_path: str, work: str | None = None) -> str:
    return render_solve_reel(SolveSpec.from_json(path), out_path, work=work)


def _slug(s: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in s.lower())[:40]
