# Install a local LLM (Ollama)

How to run distillr's prose layer on a local model via Ollama, so nothing leaves your machine and no API key is needed.

distillr never requires a model. Without one it uses the `extractive` backend and stitches the grounded claims into readable prose. A local model just makes the briefing and the "how you'd approach it" walkthrough nicer. Here's the local path.

## 1. Install Ollama

macOS / Windows: download from <https://ollama.com/download>.

Linux: this is Ollama's own install command, from <https://ollama.com/download/linux>. It pipes a script from ollama.com into `sh`, so if you'd like to read the script first, download it with `curl -fsSL https://ollama.com/install.sh -o ollama-install.sh`, look it over, then run `sh ollama-install.sh`.

```sh
curl -fsSL https://ollama.com/install.sh | sh
```

Ollama runs a background server on `http://localhost:11434`, the default distillr looks for.

## 2. Pull a model

```sh
ollama pull llama3.1:8b
```

Verify it responds:

```sh
ollama run llama3.1:8b "Say hello in five words."
```

## 3. Point distillr at it

Ollama is already the first thing `auto` tries, so if the server is up distillr will use it with no config. To pin it explicitly, in your `.env` (or as environment variables):

```sh
DISTILLR_BACKEND=ollama
DISTILLR_OLLAMA_URL=http://localhost:11434
DISTILLR_OLLAMA_MODEL=llama3.1:8b
```

## 4. Confirm distillr sees it

```sh
distillr backends
```

Expected output (the `*` marks what `auto` would pick):

```
  extractive   reachable
* ollama       reachable
  claude-code  unavailable
  openai       unavailable

auto would select: ollama
```

If `ollama` shows `unavailable`, the server isn't running or the URL is wrong. Start it with `ollama serve` and re-check.

## 5. Run it

```sh
distillr preview            # build + print, deliver nothing
distillr run                # build + deliver per your config
```

## Model / RAM tradeoffs

The model runs entirely in your RAM (or VRAM if you have a GPU). Rough guide for the default 4-bit quantized pulls:

| Model             | Pull command                | RAM needed | Notes                                        |
| ----------------- | --------------------------- | ---------- | -------------------------------------------- |
| `llama3.1:8b`     | `ollama pull llama3.1:8b`   | ~8 GB      | Good default, strong general prose.          |
| `qwen2.5:7b`      | `ollama pull qwen2.5:7b`    | ~6 GB      | Fast, crisp technical summaries.             |
| `mistral`         | `ollama pull mistral`       | ~5 GB      | 7B, lean, runs on modest laptops.            |
| `qwen2.5:3b`      | `ollama pull qwen2.5:3b`    | ~3 GB      | Fits small machines; slightly weaker prose.  |
| `llama3.1:70b`    | `ollama pull llama3.1:70b`  | ~40 GB+    | Best quality, needs a workstation / GPU.     |

Rule of thumb: a 4-bit model needs roughly its parameter count in GB of free RAM, plus a couple GB of headroom for context. If distillr feels slow, drop to a smaller model or a heavier quantization. The digest skeleton (facts, ranking, claims) is model-free and identical regardless, so a smaller model only softens the prose, never the grounding.

To switch models, pull the new one and change `DISTILLR_OLLAMA_MODEL`:

```sh
ollama pull qwen2.5:7b
DISTILLR_OLLAMA_MODEL=qwen2.5:7b distillr run
```

See also: [RUN_FULLY_LOCAL.md](RUN_FULLY_LOCAL.md) for the complete offline setup, and [SCHEDULING.md](SCHEDULING.md) to run it every morning.
