# Parses fixture feeds, so none of these touch the network

import xml.etree.ElementTree as ET

from distillr.config import Config
from distillr.sources import available
from distillr.sources.rss import _parse

ATOM = """<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <title>An Atom Paper</title>
    <link rel="alternate" href="https://journal.example/paper/1"/>
    <summary>A short &lt;b&gt;grounded&lt;/b&gt; abstract.</summary>
    <updated>2026-07-14T00:00:00Z</updated>
  </entry>
</feed>"""

RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel>
  <item>
    <title>An RSS Story</title>
    <link>https://blog.example/post</link>
    <description>Body text here.</description>
    <pubDate>Mon, 14 Jul 2026 00:00:00 GMT</pubDate>
  </item>
</channel></rss>"""


def test_all_builtin_sources_registered():
    assert set(available()) >= {"arxiv", "github", "hackernews", "huggingface", "rss"}


def test_rss_parses_atom():
    items = _parse(ET.fromstring(ATOM), "https://journal.example/feed", Config())
    assert len(items) == 1
    it = items[0]
    assert it.title == "An Atom Paper"
    assert it.url == "https://journal.example/paper/1"
    assert "grounded" in it.summary
    # HTML tags are stripped from the summary
    assert "<b>" not in it.summary


def test_rss_parses_rss2():
    items = _parse(ET.fromstring(RSS), "https://blog.example/rss", Config())
    assert len(items) == 1
    assert items[0].title == "An RSS Story"
    assert items[0].url == "https://blog.example/post"
