from distillr.config import Config
from distillr.models import Item
from distillr.select import dedupe, rank, select_lead


def test_series_filters_kind(paper_item, project_item):
    cfg = Config(series="project_of_the_day")
    lead, _ = select_lead([paper_item, project_item], cfg)
    assert lead is not None
    assert lead.kind == "project"


def test_news_series_allows_all_kinds(paper_item, project_item):
    cfg = Config(series="news_of_the_day", topics=())
    ranked = rank([paper_item, project_item], cfg)
    kinds = {it.kind for it in ranked}
    assert kinds == {"paper", "project"}


def test_dedupe_keeps_higher_engagement():
    low = Item(source="a", title="t", url="https://e.com/p", metrics={"points": 1})
    high = Item(source="b", title="t", url="https://e.com/p", metrics={"points": 99})
    out = dedupe([low, high])
    assert len(out) == 1
    assert out[0].metrics["points"] == 99


def test_deterministic_ranking(paper_item, project_item):
    cfg = Config(series="news_of_the_day")
    a = [it.uid for it in rank([paper_item, project_item], cfg)]
    b = [it.uid for it in rank([project_item, paper_item], cfg)]
    assert a == b


def test_topic_fit_promotes_relevant():
    cfg = Config(series="news_of_the_day", topics=("quantum",))
    on = Item(source="s", title="A quantum breakthrough", url="https://e.com/1", kind="news")
    off = Item(source="s", title="A cooking recipe", url="https://e.com/2", kind="news")
    lead, _ = select_lead([off, on], cfg)
    assert lead.title == "A quantum breakthrough"


def test_empty_returns_none():
    lead, also = select_lead([], Config())
    assert lead is None
    assert also == []
