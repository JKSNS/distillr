from distillr.paper_video import Paper, Segment, auto_script


def _paper():
    return Paper(
        arxiv_id="2606.11182",
        title="EEVEE: Test-time Prompt Learning in the Real World",
        authors=("Weixian Xu", "Shilong Liu", "Mengdi Wang"),
        abstract=(
            "We propose EEVEE, the first multi-dataset test-time prompt learning framework. "
            "Existing methods are designed for single-dataset settings. "
            "EEVEE introduces a router that partitions inputs into clusters. "
            "We show a 24 point improvement over prior baselines."
        ),
        pdf_path="/nonexistent.pdf",
    )


def test_auto_script_is_grounded():
    p = _paper()
    segs = auto_script(p)
    assert len(segs) >= 2
    assert segs[0].text.lower().startswith("paper of the day")
    # the middle claims must trace to the abstract's own sentences
    joined = " ".join(s.text for s in segs).lower()
    assert "router" in joined or "prompt learning" in joined
    assert "arxiv" in segs[-1].text.lower()


def test_item_carries_trusted_summary():
    p = _paper()
    it = p.item
    assert it.summary == p.abstract
    assert it.kind == "paper"
    assert it.url.endswith("2606.11182")


def test_segment_defaults():
    s = Segment("Hello world")
    assert s.caption == ""
    assert s.text == "Hello world"
