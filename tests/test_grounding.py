from distillr.distill.grounding import build_claims
from distillr.models import Item


def test_claims_are_grounded_in_support(paper_item):
    claims = build_claims(paper_item)
    assert claims
    for c in claims:
        # every claim's support must be a verbatim slice of the trusted summary
        assert c.support in paper_item.clean_summary


def test_first_person_rewritten_to_third(paper_item):
    claims = build_claims(paper_item)
    joined = " ".join(c.text for c in claims).lower()
    assert " we " not in f" {joined} "
    assert "our " not in joined
    assert "the work proposes" in joined or "the authors" in joined


def test_empty_summary_falls_back_to_title():
    it = Item(source="s", title="Just A Title", url="https://e.com/x", summary="")
    claims = build_claims(it)
    assert len(claims) == 1
    assert claims[0].text == "Just A Title"


def test_signal_sentences_preferred():
    it = Item(
        source="s",
        title="t",
        url="https://e.com/x",
        summary=(
            "The weather today is mild and pleasant across the region. "
            "We propose a novel method that achieves state-of-the-art results. "
            "Lunch was served at noon in the cafeteria downstairs."
        ),
    )
    texts = " ".join(c.text for c in build_claims(it, max_claims=1)).lower()
    assert "method" in texts or "state-of-the-art" in texts
