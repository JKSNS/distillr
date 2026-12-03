# How the reel is made

Every stage of the paper-of-the-day pipeline, with the tools, models and settings
each one uses.

![Reel pipeline in detail](../media/diagram-flow.png)

It runs in four phases: ground the facts with no model, speak them with a neural
voice, build the visuals from the real paper, and edit on a timeline set by the
narration.

## Stage by stage

| Stage | Tool | Model / config | Why it matters |
|---|---|---|---|
| Fetch | urllib, PyMuPDF | arXiv API; PDF rasterized at 300 dpi | keyless; the real paper, not a summary of it |
| Ground | `distill/grounding.py` | no model; sentence lift + first-to-third-person rewrite | facts can't be hallucinated |
| Script | auto, or a hand-tuned JSON | 5 beats: hook, problem, approach, result, why | reads well as spoken narration |
| Voice | edge-tts | `en-US-AndrewNeural`, rate `+8%`, per-segment mp3 | neural voice, no API key; swap to Ava, Aria, or Jenny |
| Cards | Pillow | frozen navy-to-teal gradient, DejaVu, signal-teal kicker | one visual system across every reel |
| Figure | PyMuPDF | caption-search for "Figure 1", or an explicit `figure_crop`, at 300 dpi | the paper's own figure, sharp |
| Motion | ffmpeg | zoompan push-in on cards, crop-scroll on pages | movement without a heavy renderer |
| Timeline | ffprobe | each clip's length is set to its narration segment's length | audio and video always line up |
| Captions | ffmpeg + libass | ASS subtitles, 7-word cues, acronym-aware, synced | readable and on-brand |
| Mux | ffmpeg | h264 crf 22, aac 160k, `+faststart` | social-ready 1080x1920 |

## What's different here

1. **Grounded by construction.** The factual spine is built with no model, so the
   reel can't state a number the paper didn't. A model, when used, only smooths
   the prose from those grounded claims; it never introduces facts.
2. **The paper's own figure.** Not a generated illustration. The actual Figure 1,
   located by its caption or a precise crop, rendered sharp at 300 dpi.
3. **Narration-driven timeline.** Every visual clip is cut to the exact length of
   its narration segment, so the voice and the picture stay in sync with no manual
   timing.
4. **No keys.** arXiv and edge-tts need no account. Everything runs on a laptop,
   though edge-tts calls Microsoft's online voice service for the narration.
5. **One frozen visual system.** Every reel shares the same palette and layout, so
   a run of daily videos reads as one series rather than a pile of clips.
6. **Repeatable.** The same paper and script give the same narration text and the
   same cards.

## The command

```bash
distillr paper-video --arxiv 2606.11182 --out eevee.mp4 \
    --script examples/paper_of_the_day/eevee.script.json
```

You tune the voice, the exact wording of each beat, and the featured figure in the
script file. See [PAPER_VIDEO.md](PAPER_VIDEO.md) for its format.

## The diagram source

<details>
<summary>Mermaid source (edit and re-render if you change the flow)</summary>

```mermaid
flowchart TB
    AX(["arXiv id"]) --> FETCH["fetch: urllib + PyMuPDF, PDF at 300 dpi"]
    subgraph GROUND["1 - GROUND (no model)"]
        FETCH --> ABS["trusted text: the abstract"]
        ABS --> CLAIMS["claim ledger: grounding.py"]
        CLAIMS --> SCRIPT["5-beat script"]
    end
    subgraph VOICE["2 - VOICE (neural, no key)"]
        SCRIPT --> TTS["edge-tts, en-US-AndrewNeural, +8%"]
        TTS --> DUR["per-segment durations, ffprobe"]
    end
    subgraph VIS["3 - VISUALS (PyMuPDF + Pillow)"]
        FETCH --> INTRO["intro card"]
        FETCH --> SCROLL["page stack"]
        FETCH --> FIG["featured figure"]
        FETCH --> OUTRO["outro card"]
    end
    subgraph EDIT["4 - EDIT (ffmpeg)"]
        INTRO --> CONCAT["zoompan / scroll, concat h264"]
        SCROLL --> CONCAT
        FIG --> CONCAT
        OUTRO --> CONCAT
        DUR --> CONCAT
        CONCAT --> CAP["burn captions, libass ASS"]
        TTS --> MUX["mux narration, aac 160k"]
        CAP --> MUX
    end
    MUX --> OUT(["1080x1920 reel"])
```

</details>
