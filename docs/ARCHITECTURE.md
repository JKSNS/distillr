# Architecture

How distillr turns a pile of feeds into one grounded digest, and why it's built
the way it is.

## The one idea: a trust boundary

Every source produces an `Item`. The `summary` field on an item is **trusted**
text: it came verbatim from the source, such as an abstract or a repo
description. Any sentence a language model writes is **untrusted** until it can
be traced back to that trusted text.

distillr keeps the two apart on purpose:

- The **factual skeleton** (which item leads, and the grounded claim bullets) is
  built with *no model at all*. It can't hallucinate, because every claim is a
  sentence lifted from the source with its exact span kept alongside.
- The **prose** (a short briefing and a "how you'd approach it" walkthrough) is
  the only part a model writes, and the prompt anchors it to the grounded claims.
  If no model is reachable, this layer is skipped and you still get a useful
  digest.

That split is what lets distillr run fully offline, with a local model, or with a
cloud model, and behave sensibly in every case.

## Pipeline

```mermaid
flowchart LR
    subgraph Sources["sources (public, no key)"]
        A[arXiv]
        H[HF daily papers]
        N[Hacker News]
        G[GitHub]
        R[RSS / Atom]
    end
    A & H & N & G & R --> C[collect]
    C --> D[dedupe + rank<br/>deterministic, no model]
    D --> L[select lead<br/>paper / project / news of the day]
    L --> K[ground: claim ledger<br/>no model]
    K --> B{prose backend?}
    B -- ollama / claude-code / openai --> P[briefing + walkthrough]
    B -- none reachable --> E[extractive prose]
    P --> DG[Digest]
    E --> DG
    DG --> O1[stdout]
    DG --> O2[file: md, card]
    DG --> O3[Discord webhook]
```

Source fetches are isolated. One flaky feed is caught, logged, and skipped, so it
never sinks the run. Ranking blends three normalized signals and is fully
deterministic, so the same inputs always pick the same lead. The signals are
engagement (upvotes, points, and stars, log-scaled), topic fit (your configured
topics), and freshness (recency decay).

## Modules

```mermaid
flowchart TD
    cli[cli.py] --> pipe[pipeline.build_digest]
    pipe --> src[sources/*]
    pipe --> sel[select.py]
    pipe --> gr[distill/grounding.py]
    pipe --> be[distill/backends.py]
    cli --> dl[deliver/*]
    dl --> rn[render/*]
    src --> mdl[models.Item]
    gr --> mdl2[models.Claim]
    pipe --> dg[models.Digest]
    rn --> pal[render/palette.py]
```

| Area | Files | Does |
|---|---|---|
| Model | `models.py` | `Item`, `Claim`, `Digest`; the trust boundary; markdown rendering |
| Config | `config.py` | one flat object, env plus `.env`, zero-config defaults |
| Sources | `sources/*` | one adapter per feed, self-registering; `register()` for your own |
| Select | `select.py` | dedupe, rank, and pick the lead, deterministically |
| Distill | `distill/grounding.py`, `distill/backends.py`, `distill/prompts.py` | claim ledger (no model) plus optional prose |
| Render | `render/card.py`, `render/video.py`, `render/palette.py` | PNG card, optional mp4, one fixed palette |
| Deliver | `deliver/*` | stdout, file, Discord webhook |

## Design choices worth knowing

- **Zero required dependencies.** Everything in the base path is standard library:
  HTTP over `urllib`, feeds parsed with `xml.etree`. Pillow and ffmpeg are
  optional, only for cards and video. The point is a five-minute clone-and-run.
- **Deterministic skeleton, reproducible id.** `Digest.content_id` hashes the
  lead and the grounded claims, not the prose. Two runs that grounded the same
  facts share an id, which makes de-duplication across days trivial.
- **Operator-in-the-loop delivery.** distillr posts for you to read and approve.
  It doesn't publish anywhere on your behalf. Discord delivery is a single
  webhook, nothing heavier.
- **One palette, one shape.** Cards use a single fixed gradient and the same
  narrative shape, so a run of daily output reads as one series rather than a
  random pile.
