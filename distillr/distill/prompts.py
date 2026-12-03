# Both prompts tell the model to use only the grounded claims and add no new facts

from __future__ import annotations

from ..models import Claim, Item

_GROUND_RULES = (
    "Rules:\n"
    "- Use ONLY the facts in FACTS below. Do not add numbers, results, or claims "
    "that are not there.\n"
    "- If something is not stated, do not speculate about it.\n"
    "- Neutral, third-person reporting voice. No hype words, no emoji, no "
    "first person.\n"
)


def _facts_block(item: Item, claims: list[Claim]) -> str:
    lines = [f"TITLE: {item.title}", f"SOURCE: {item.source}", "FACTS:"]
    for c in claims:
        lines.append(f"- {c.text}")
    return "\n".join(lines)


def narrative_prompt(item: Item, claims: list[Claim]) -> str:
    return (
        "Write a tight 90-130 word briefing about the item below, for a technical "
        "reader skimming a daily digest. Structure it as: one-line hook, the "
        "problem it addresses, the approach, and why it matters. "
        f"{_GROUND_RULES}\n{_facts_block(item, claims)}\n\nBriefing:"
    )


def solution_prompt(item: Item, claims: list[Claim]) -> str:
    return (
        "In 4-6 short bullet points, sketch how a competent engineer would apply "
        "or reproduce the idea below in practice: the key steps, what to watch out "
        "for, and how you'd know it worked. Stay concrete and grounded in the "
        "facts; if a detail isn't given, say what you would need rather than "
        "inventing it. "
        f"{_GROUND_RULES}\n{_facts_block(item, claims)}\n\nApproach:"
    )
