# Picks the few sentences of an abstract or description that say the most, and moves
# "we propose" into the third person. Each claim keeps its exact source sentence in support

from __future__ import annotations

import re

from ..models import Claim, Item

_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")

# First person to third person, applied in this order
_VOICE = [
    (re.compile(r"\bwe\s+propose\b", re.I), "the work proposes"),
    (re.compile(r"\bwe\s+present\b", re.I), "the work presents"),
    (re.compile(r"\bwe\s+introduce\b", re.I), "the work introduces"),
    (re.compile(r"\bwe\s+show\b", re.I), "the authors show"),
    (re.compile(r"\bwe\s+demonstrate\b", re.I), "the authors demonstrate"),
    (re.compile(r"\bwe\s+find\b", re.I), "the authors find"),
    (re.compile(r"\bwe\s+propose\b", re.I), "the work proposes"),
    (re.compile(r"\bour\b", re.I), "the"),
    (re.compile(r"\bwe\b", re.I), "the authors"),
    (re.compile(r"\bin this paper\b", re.I), "in the paper"),
]

_SIGNAL = (
    "propose",
    "present",
    "introduce",
    "show",
    "achieve",
    "outperform",
    "improve",
    "state-of-the-art",
    "sota",
    "benchmark",
    "method",
    "approach",
    "result",
    "demonstrate",
    "novel",
    "framework",
    "faster",
    "accuracy",
)


def build_claims(item: Item, max_claims: int = 5) -> list[Claim]:
    text = item.clean_summary
    if not text:
        # With no text to quote, the title is the only grounded fact
        return [Claim(text=item.title.strip(), support=item.title.strip())]

    sentences = [s.strip() for s in _SENT_SPLIT.split(text) if len(s.strip()) > 25]
    if not sentences:
        sentences = [text]

    ranked = sorted(
        enumerate(sentences),
        key=lambda pair: (_signal_score(pair[1]), -pair[0]),
        reverse=True,
    )
    # Back in reading order
    chosen = sorted((idx for idx, _ in ranked[:max_claims]))

    claims: list[Claim] = []
    for idx in chosen:
        raw = sentences[idx]
        claims.append(Claim(text=_third_person(raw), support=raw))
    return claims


def _signal_score(sentence: str) -> int:
    low = sentence.lower()
    return sum(1 for kw in _SIGNAL if kw in low)


def _third_person(sentence: str) -> str:
    out = sentence
    for pat, repl in _VOICE:
        out = pat.sub(repl, out)
    # The substitutions can leave a doubled "the the"
    out = re.sub(r"\bthe the\b", "the", out, flags=re.I)
    return out[0].upper() + out[1:] if out else out
