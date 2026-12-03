# Paper-of-the-day video

The reel: a vertical, narrated video built from a real arXiv paper. Optional tier.

## Install

```bash
pip install -e '.[video]'   # PyMuPDF, Pillow, numpy, edge-tts
```

It also needs the **ffmpeg** binary on PATH (`apt install ffmpeg` or `brew install ffmpeg`).

## Make one

```bash
distillr paper-video --arxiv 2606.11182 --out eevee.mp4 \
    --script examples/paper_of_the_day/eevee.script.json
```

Without `--script`, the narration is written automatically from the paper's own
abstract sentences (grounded, no model needed). The script file lets you hand-tune
the voice, the exact wording, and the featured figure.

## What it builds

1. A branded intro card: title, authors, and the paper's own logo if it has one.
2. A scroll through the actual paper pages.
3. A featured figure. By default it locates the "Figure 1" caption and crops the
   region above it; pass `figure_crop` in the script for a precise region.
4. An arXiv outro.

All over a neural voiceover (edge-tts) with synced captions. Output is 1080x1920.

## Script format

```json
{
  "arxiv_id": "2606.11182",
  "voice": "en-US-AndrewNeural",
  "rate": "+8%",
  "figure_headline": "As tasks pile on, prior methods forget. EEVEE keeps its gains.",
  "figure_callout": "+24.32 points over DeepSeek-V3.2, up to 48.2% over prior SOTA.",
  "figure_crop": [0.096, 0.556, 0.932, 0.761],
  "segments": [
    { "text": "Paper of the day. ..." },
    { "text": "Most methods ..." }
  ]
}
```

- `segments` are spoken in order. The first is the intro (over the intro card),
  the last is the outro, the second-to-last plays over the figure, and the rest
  play over the paper scroll.
- Spell acronyms for the voice (for example `G E P A`); captions collapse them
  back to `GEPA`.
- `figure_crop` is `[x0, y0, x1, y1]` as page fractions (0 to 1).

## Voices

Any edge-tts voice works. List them with `edge-tts --list-voices`. A few good ones:

- `en-US-AndrewNeural` (warm male)
- `en-US-AvaNeural` (warm female)
- `en-US-AriaNeural` (clear female)
- `en-US-JennyNeural` (friendly female)

Set the voice in the script (`"voice": "..."`) or with `--voice`.

## Grounding

The factual content comes from the abstract. Auto-generated narration is lifted
from the abstract's own sentences, and the figure is the paper's real figure.
When you hand-write a script, keep the numbers matched to the paper; the tool does
not check your prose for you.
