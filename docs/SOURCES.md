# Sources

Every built-in content source, what it pulls, the config that controls it, and two ways to add your own.

List what's registered at any time:

```sh
distillr sources
```

None of the built-in sources require an API key. distillr runs on a fresh checkout with the default source set (`arxiv,huggingface,hackernews,github`).

## Built-in sources

### `arxiv`

- **Pulls:** the most recent submissions in your configured arXiv categories, via the public arXiv Atom query API. The abstract comes back as trusted text and is quoted directly.
- **Best for:** the `paper_of_the_day` series.
- **Config:** `DISTILLR_ARXIV_CATEGORIES` (default `cs.AI,cs.LG,cs.CL,cs.CR`), `DISTILLR_MAX_ITEMS_PER_SOURCE`.
- **Key:** none.

### `huggingface`

- **Pulls:** the Hugging Face daily papers list, a hand-curated daily set, carrying upvote and comment counts through as ranking signals.
- **Best for:** `paper_of_the_day`. The community upvote signal is a strong "paper of the day" prior.
- **Config:** `DISTILLR_MAX_ITEMS_PER_SOURCE`.
- **Key:** none.

### `hackernews`

- **Pulls:** the current Hacker News front page from the Algolia search API, with points as a ranking signal. If the front page comes back empty, it falls back to recent stories with more than 20 points. Your topics are applied by the ranker, not the query.
- **Best for:** `news_of_the_day` and `project_of_the_day`.
- **Config:** `DISTILLR_MAX_ITEMS_PER_SOURCE`.
- **Key:** none.

### `github`

- **Pulls:** recently-created, fast-rising repositories (created in the last week, most-starred first) via the public GitHub search API, an approximation of "trending".
- **Best for:** `project_of_the_day`.
- **Config:** `DISTILLR_GITHUB_LANGUAGE` (e.g. `rust`, `python`; empty = any), `DISTILLR_MAX_ITEMS_PER_SOURCE`.
- **Key:** none required. An optional `GITHUB_TOKEN` environment variable (a plain GitHub personal access token, **not** a `DISTILLR_*` variable) is used only if present, purely to raise the API rate limit. Never required.

### `rss`

- **Pulls:** any Atom or RSS 2.0 feeds you list. Parsing is stdlib-only and handles both `<item>` (RSS 2.0) and `<entry>` (Atom).
- **Best for:** anything distillr has no dedicated adapter for: journal feeds, lab blogs, newsletters, saved-search alerts.
- **Config:** `DISTILLR_RSS_FEEDS` (comma-separated feed URLs; empty by default, so the source yields nothing until you set it).
- **Key:** none.

Choose which sources run with `DISTILLR_SOURCES` (or `--sources`):

```sh
DISTILLR_SOURCES=arxiv,huggingface distillr run
distillr run --sources github,hackernews --series project_of_the_day
```

## Add your own source

### (a) No code: point `rss` at any feed

The `rss` source is the escape hatch. Any Atom/RSS URL you add to `DISTILLR_RSS_FEEDS` is ingested with no code changes. Include `rss` in your source list so the adapter runs:

```sh
DISTILLR_SOURCES=arxiv,rss
DISTILLR_RSS_FEEDS=https://example.org/journal/feed.atom,https://example.com/alerts/rss
```

Things you can plug in this way:

- **A journal's Atom feed.** Most journals publish a per-issue or per-section Atom/RSS feed. Look for an RSS icon or a `/feed`, `.atom`, or `/rss` link on the journal's "latest articles" page and paste that URL.
- **An IEEE Xplore saved-search alert feed.** IEEE Xplore lets you turn a search into an RSS alert:
  1. Run your search on <https://ieeexplore.ieee.org> (keywords, filters, whatever you'd normally search for).
  2. On the results page, open the **Set Search Alerts** / RSS option (an RSS icon appears near the results header).
  3. Copy the alert's RSS feed URL it gives you.
  4. Add that URL to `DISTILLR_RSS_FEEDS`.

  Now the day's new matches for that saved search flow into distillr's ranking alongside arXiv and the rest.

Each RSS item becomes an `Item` with `source="rss:<host>"`, its title/link, the entry summary (HTML stripped) as trusted text, and `kind="news"`.

### (b) Write a source in ~15 lines

A source is a function `fetch(cfg) -> list[Item]` registered by name. Drop this in a module and import it, or add it to `distillr/sources/` and register it there:

```python
from distillr.config import Config
from distillr.models import Item
from distillr.sources import register


def fetch(cfg: Config) -> list[Item]:
    # ... call your API / read your feed, then map each row onto an Item ...
    return [
        Item(
            source="mysource",              # short id, shows in `distillr sources`
            title="Retrieval-augmented agents survey",
            url="https://example.org/papers/123",
            summary="Verbatim trusted text from the source: quotable, not model output.",
            authors=("A. Researcher", "B. Coauthor"),
            published="2026-07-14",         # ISO 8601, best effort
            tags=("agent", "retrieval"),
            kind="paper",                    # paper | project | news
            metrics={"citations": 12.0},     # optional ranking signals
        )
    ]


register("mysource", fetch)
```

Then include it:

```sh
DISTILLR_SOURCES=arxiv,mysource distillr run
```

A few things keep the digest grounded in what the source said:

- Put only **verbatim source text** in `summary`: it's the trusted text distillr grounds its claims in. Never place model output there.
- Return `[]` on any fetch error rather than raising; a flaky source must never sink the whole run (the built-in adapters all do this).
- `metrics` values (upvotes, stars, points, citations) feed the deterministic ranker; provide them when the source has a popularity signal.
- `Item` is frozen and hashes to a stable `uid` from its canonical URL, so duplicates across sources dedupe automatically.
