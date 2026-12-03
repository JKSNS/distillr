# distillr

**A self-hosted daily digest and video studio for research papers, competitive programming, and CTF solving.**

distillr has two halves. The first is a grounded daily digest: it pulls the day's
most notable research and tools from open sources (arXiv, Hugging Face daily
papers, Hacker News, GitHub, or any RSS feed), selects a lead, and renders it as
clean markdown or a shareable card. The second is a video studio that turns the
same material into narrated vertical reels in three series, each with a neural
voiceover and synced captions.

The digest runs on the Python standard library alone and needs no account or API
key. The video tier is optional.

Tech report available here: https://jackson.stephens.sh/projects/distillr

## Quickstart

```bash
git clone https://github.com/JKSNS/distillr.git
cd distillr
pip install -e .          # digest only, no dependencies
pip install -e '.[video]' # add the video studio (also requires ffmpeg)

distillr run              # today's paper of the day, as markdown
```

The digest works with no model and no configuration, using a grounded no-model
mode. To generate written prose, point it at a model:

```bash
DISTILLR_BACKEND=ollama distillr run        # fully local
DISTILLR_BACKEND=claude-code distillr run   # use the Claude Code CLI
distillr backends                           # show which backends are reachable
```

## Three series on video

One engine renders all three. It handles the voiceover, the timing, the captions,
and the visual style; each series differs only in what fills the middle.

![One engine, three series](media/diagram-trifecta.png)

<p align="center">
  <img src="media/examples/preview-dev.gif" width="30%" alt="dev solve of the day" />
  <img src="media/examples/preview-paper.gif" width="30%" alt="paper of the day" />
  <img src="media/examples/preview-ctf.gif" width="30%" alt="CTF solve of the day" />
</p>

<p align="center">
  <em>Featured examples: Maximum Subarray, EEVEE, and Return to Win.</em>
</p>

| Series | What it shows | Command |
|---|---|---|
| Dev Solve of the Day | the problem, the solution code, the complexity reveal | `distillr solve-video --spec <spec.json>` |
| Paper of the Day | a scroll through the real paper and its Figure 1 | `distillr paper-video --arxiv <id>` |
| CTF Solve of the Day | recon, the bug, the exploit, and the flag | `distillr ctf-video --spec <spec.json>` |

Nine finished reels, three per series, and the commands that produced them are in
[docs/EXAMPLES.md](docs/EXAMPLES.md). Each one comes out of a single command, with no
editing after it renders.

## How a reel is built

<p align="center">
  <img src="media/examples/preview-paper.gif" width="300" alt="paper-of-the-day reel preview" />
</p>

<p align="center">
  <a href="media/examples/paper-eevee.mp4">Watch the full paper reel (mp4, with voiceover)</a>
</p>

The paper reel is the clearest example. One command turns an arXiv id into a
vertical video: a branded title card, a scroll through the actual pages, the
paper's own Figure 1 lifted onto a card with a grounded callout, and a closing
card, all over a neural voiceover with synced captions.

```bash
distillr paper-video --arxiv 2606.11182 --out eevee.mp4 \
    --script examples/paper_of_the_day/eevee.script.json
```

The figure is the paper's own, and by default the narration is lifted from the
paper's abstract. A script file lets you hand-tune the wording, and then it's up to
you to keep its numbers matched to the paper.

The papers in the example reels belong to their authors; they're credited in
[docs/EXAMPLES.md](docs/EXAMPLES.md#paper-credits).

![Reel pipeline](media/diagram-reel.png)

See [docs/PAPER_VIDEO.md](docs/PAPER_VIDEO.md) for voices, figure selection, and
tuning, and [docs/PIPELINE.md](docs/PIPELINE.md) for the complete flow with the
model and settings used at each stage.

## The daily digest

The digest selects one lead per run. Choose the series with `--series`:

| Series | `--series` | Leads with | Sources |
|---|---|---|---|
| Paper of the Day | `paper_of_the_day` | a research paper | arxiv, huggingface |
| Project of the Day | `project_of_the_day` | a rising repository | github |
| Tech Digest | `news_of_the_day` | anything notable | hackernews, rss |

Each run produces a markdown digest with a headline, a few bullet claims lifted
directly from the source, an optional model-written briefing, and a short list of
related items. Add `--card` for a PNG, or use the video commands above for
a reel.

## How it works

![Digest pipeline](media/diagram-pipeline.png)

distillr is built around a trust boundary. The factual skeleton, which item leads
and which claims it makes, is assembled with no model, so it can't hallucinate:
every bullet retains the exact source sentence it came from. A model writes only
the surrounding prose, and only from those grounded claims. The output is therefore
consistent whether distillr runs offline, on a local model, or on a cloud one.

## Architecture

![Module map](media/diagram-modules.png)

The full design, including the trust boundary, is in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Model backends

`DISTILLR_BACKEND` selects how prose is written. The default, `auto`, tries each
backend in order and uses the first one that's reachable. If that one fails, for
example a `claude` CLI that isn't logged in, `auto` moves on to the next, and
`extractive` always answers.

| Backend | Description | Requires |
|---|---|---|
| `extractive` | no model; deterministic prose from the grounded claims | nothing |
| `ollama` | a local model over the Ollama API, fully offline | Ollama and a pulled model |
| `claude-code` | the Claude Code CLI in headless mode (`claude -p`) | the `claude` CLI |
| `openai` | any OpenAI-compatible chat endpoint | a base URL and key |

See [docs/INSTALL_LOCAL_LLM.md](docs/INSTALL_LOCAL_LLM.md) and
[docs/RUN_IN_CLAUDE_CODE.md](docs/RUN_IN_CLAUDE_CODE.md).

## Sources

Every built-in source uses a public endpoint that needs no API key: arXiv, Hugging
Face daily papers, Hacker News, GitHub, and a generic RSS/Atom adapter that accepts
any feed, such as an IEEE Xplore alert, a journal feed, or a blog. Adding a source
takes about fifteen lines with `register()`. See [docs/SOURCES.md](docs/SOURCES.md).

## Delivery

`DISTILLR_DELIVER` accepts any combination of `stdout`, `file`, and `discord`.
Discord delivery is a single webhook. distillr posts for you to review; it doesn't
publish anywhere on its own. See [docs/DELIVERY.md](docs/DELIVERY.md).

## Configuration

Every setting is a `DISTILLR_*` environment variable or a line in a `.env` file,
and command-line flags take precedence. The full reference is
[`.env.example`](.env.example).

## Reference deployment

A daily cron job builds the paper of the day through a local Ollama model, writes
the markdown and a card to a dated folder, and posts the card to a private Discord
channel for review. That configuration is in
[`examples/config.daily-review.env`](examples/config.daily-review.env). Three
scheduling options (plain cron, a systemd timer, and Claude Code's `/schedule`)
are documented in [docs/SCHEDULING.md](docs/SCHEDULING.md).

## Roadmap

- **Deeper paper reading:** dwell on the sections that matter and narrate section
  by section, rather than only the first pages.
- **More extracted evidence:** surface additional figures and tables, and lift key
  quotes and equations onto their own cards.
- **Refined editing:** beat-matched cuts, subtle motion on figures, an optional
  music bed, and word-level caption timing.
- **Model-written narration:** allow a local or cloud backend to draft the script
  from the grounded claims, within the trust boundary.
- **Additional video series:** a reel for the project of the day, built from a
  repository, and a multi-item digest reel.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): the trust boundary and the pipeline
- [Paper-of-the-day video](docs/PAPER_VIDEO.md): the reel, voices, and tuning
- [Pipeline in detail](docs/PIPELINE.md): the full flow, models, and configuration
- [Example reels](docs/EXAMPLES.md): nine generated reels across the three series
- [Install a local model](docs/INSTALL_LOCAL_LLM.md): Ollama, offline
- [Run in Claude Code](docs/RUN_IN_CLAUDE_CODE.md): the CLI backend and scheduling
- [Run fully local](docs/RUN_FULLY_LOCAL.md): no cloud, no keys
- [Scheduling](docs/SCHEDULING.md): cron, systemd, and `/schedule`
- [Sources](docs/SOURCES.md): the built-in sources and how to add your own
- [Delivery](docs/DELIVERY.md): stdout, file, and Discord

## Development

```bash
pip install -e '.[dev]'
pytest        # runs offline
ruff check .
```

## License

Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0): free to
use, share, and adapt with attribution, for non-commercial use. See
[LICENSE](LICENSE).
