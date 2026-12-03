from distillr.models import Claim, Digest, Item


def test_uid_dedupes_pdf_and_abs(paper_item):
    pdf = Item(source="arxiv", title="x", url="https://arxiv.org/pdf/2601.00001")
    abs_ = Item(source="arxiv", title="y", url="https://arxiv.org/abs/2601.00001")
    assert pdf.uid == abs_.uid


def test_uid_stable_across_scheme_and_www():
    a = Item(source="s", title="t", url="https://www.example.com/paper/")
    b = Item(source="s", title="t", url="http://example.com/paper")
    assert a.uid == b.uid


def test_digest_markdown_has_sections(paper_item):
    claims = [Claim("The work proposes an agent.", "We propose an agent.")]
    d = Digest(lead=paper_item, claims=claims, narrative="A briefing.", solution="- step one")
    md = d.markdown()
    assert "Paper of the Day" in md
    assert "The gist" in md
    assert "How you'd approach it" in md
    assert paper_item.url in md


def test_content_id_ignores_prose(paper_item):
    claims = [Claim("c1", "s1"), Claim("c2", "s2")]
    a = Digest(lead=paper_item, claims=claims, narrative="one")
    b = Digest(lead=paper_item, claims=claims, narrative="totally different prose")
    assert a.content_id == b.content_id


def test_card_text_shape(paper_item):
    claims = [Claim("c1", "s1"), Claim("c2", "s2")]
    d = Digest(lead=paper_item, claims=claims, series="paper_of_the_day")
    kicker, title, bullets = d.card_text()
    assert kicker == "PAPER OF THE DAY"
    assert title == paper_item.title
    assert bullets == ["c1", "c2"]
