# Changelog

## 0.1.1

- A model backend that errors, times out, answers with nothing or prints a login
  prompt now counts as failed. `auto` moves on to the next backend and finally
  to `extractive`, and says which ones it skipped on stderr. Before, a logged-out
  `claude` CLI put "Not logged in" into the digest.
- Docs: credits for the papers in the example reels, a link to Ollama's install
  page, and the quickstart near the top of the README.

## 0.1.0

First public release.

- Three series over one pipeline: paper / project / news of the day.
- Sources with no API key: arXiv, Hugging Face daily papers, Hacker News,
  GitHub, and a generic RSS/Atom adapter.
- Grounded claim ledger built without a model (the trust boundary).
- Prose backends: `extractive` (no model), `ollama`, `claude-code`, `openai`,
  and an `auto` fallback.
- Delivery to stdout, a dated file archive, or a Discord webhook.
- Optional PNG cards (Pillow) and mp4 clips (ffmpeg).
- Zero required dependencies in the base install, and an offline test suite.
