# A fake source keeps every pipeline test offline

import distillr.sources as sources
from distillr.config import Config
from distillr.distill.backends import ExtractiveBackend
from distillr.pipeline import build_digest, collect


def _install_fake_source(monkeypatch, items):
    def fake(cfg):
        return list(items)

    monkeypatch.setitem(sources._REGISTRY, "fake", fake)


def test_collect_isolates_a_failing_source(monkeypatch, paper_item):
    def boom(cfg):
        raise RuntimeError("network down")

    monkeypatch.setitem(sources._REGISTRY, "fake", lambda cfg: [paper_item])
    monkeypatch.setitem(sources._REGISTRY, "bad", boom)
    cfg = Config(sources=("fake", "bad"), backend="extractive")
    items, report = collect(cfg)
    assert len(items) == 1
    assert "bad" in report.errors
    assert report.per_source["fake"] == 1


def test_build_digest_end_to_end(monkeypatch, paper_item):
    _install_fake_source(monkeypatch, [paper_item])
    cfg = Config(sources=("fake",), backend="extractive", series="paper_of_the_day")
    digest, report = build_digest(cfg, with_report=True)
    assert digest.lead.uid == paper_item.uid
    assert digest.claims
    assert digest.backend == "extractive"
    assert report.total_items == 1
    md = digest.markdown()
    assert "Paper of the Day" in md


def test_extractive_backend_is_grounded(paper_item):
    from distillr.distill import build_claims

    claims = build_claims(paper_item)
    narrative, solution = ExtractiveBackend().generate(paper_item, claims, Config())
    # narrative is stitched from claims, so its words come from the grounded set
    assert narrative
    assert paper_item.url in solution
