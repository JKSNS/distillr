# Run distillr fully local

The self-hosted path: your own machine fetches public feeds, a local model writes the prose, and the digest is written to disk. No API keys and no cloud model.

## What "fully local" means here

distillr makes exactly two kinds of network calls, and both are to public, keyless endpoints:

- **Source fetches.** arXiv (`export.arxiv.org`), Hacker News (`hn.algolia.com`), GitHub search (`api.github.com`), Hugging Face daily papers (`huggingface.co`), and any RSS/Atom feeds you add. None require an API key. (An optional `GITHUB_TOKEN` only raises GitHub's rate limit; it's never required.)
- **The model.** Runs on your own machine via Ollama. Nothing about the content leaves your network.

Delivery to a file is entirely local. There's no telemetry and no phone-home.

## 1. Clone and install

```sh
git clone https://github.com/JKSNS/distillr.git ~/distillr
cd ~/distillr
python3 -m pip install -e .
```

The base install has **zero required third-party dependencies**: it runs on the Python standard library (3.10+). (Optional: `pip install -e '.[media]'` adds Pillow for PNG cards.)

## 2. Set up the local model

Install Ollama and pull a model (full details in [INSTALL_LOCAL_LLM.md](INSTALL_LOCAL_LLM.md)). The first line is Ollama's own Linux install command from <https://ollama.com/download/linux>; it runs a script from ollama.com, which you can download and read first (INSTALL_LOCAL_LLM.md shows how). On macOS or Windows, use the installer from <https://ollama.com/download> instead:

```sh
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.1:8b
```

## 3. Configure for offline + file output

Copy the example config and edit it:

```sh
cp examples/config.fully-local.env .env
```

The important lines:

```sh
DISTILLR_BACKEND=ollama
DISTILLR_OLLAMA_URL=http://localhost:11434
DISTILLR_OLLAMA_MODEL=llama3.1:8b
DISTILLR_DELIVER=file
DISTILLR_OUT_DIR=out
```

No `DISTILLR_OPENAI_API_KEY`, no `DISTILLR_DISCORD_WEBHOOK_URL`; neither is needed on this path.

## 4. Verify and run

```sh
distillr backends     # ollama should show "reachable" and be selected
distillr sources      # lists arxiv, github, hackernews, huggingface, rss
distillr preview      # build + print, write nothing
distillr run          # build + write markdown under out/<date>/
```

Each run writes `out/<YYYY-MM-DD>/<series>-<id>.md`. Files are named by content id and date, so daily runs accumulate a browsable archive without ever overwriting an earlier one.

## 5. Run it every morning

Add a cron entry (see [SCHEDULING.md](SCHEDULING.md) for systemd and wrapper-script variants):

```cron
0 7 * * * cd ~/distillr && /usr/bin/env distillr run --deliver file >> ~/distillr/run.log 2>&1
```

That's the whole loop: public feeds in, a local model for the prose, markdown on your disk, and no keys anywhere.
