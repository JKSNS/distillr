# Turns an arXiv id into a 1080x1920 reel: an intro card, a scroll through the pages,
# the paper's Figure 1 on a card, and an outro, over an edge-tts voiceover with captions,
# so it needs the [video] extra and ffmpeg on PATH. The text digest doesn't use any of it

from __future__ import annotations

import json
import re
import subprocess
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from .distill.grounding import build_claims
from .models import Item
from .render import palette

W, H = 1080, 1920
FPS = 30
MARGIN = 84
_ARXIV_API = "http://export.arxiv.org/api/query?id_list={}"
_DEJA = "/usr/share/fonts/truetype/dejavu"


@dataclass
class Paper:
    arxiv_id: str
    title: str
    authors: tuple[str, ...]
    abstract: str
    pdf_path: str
    affiliation: str = ""

    @property
    def item(self) -> Item:
        return Item(
            source="arxiv",
            title=self.title,
            url=f"https://arxiv.org/abs/{self.arxiv_id}",
            summary=self.abstract,
            authors=self.authors,
            kind="paper",
        )


@dataclass
class Segment:
    # What's spoken, so acronyms can be spelled out for the voice, like "G E P A"
    text: str
    # What's shown, when it should differ from a cleaned-up text
    caption: str = ""


@dataclass
class ReelConfig:
    voice: str = "en-US-AndrewNeural"
    rate: str = "+8%"
    figure_headline: str = ""
    figure_callout: str = ""
    # A hand-picked figure region as page fractions (x0, y0, x1, y1) from 0 to 1,
    # used instead of finding the figure by its caption
    figure_crop: tuple[float, float, float, float] | None = None


def fetch_arxiv(arxiv_id: str, work: Path, ua: str = "distillr/0.1") -> Paper:
    arxiv_id = arxiv_id.split("/")[-1].replace("abs", "").strip("v ")
    xml = urllib.request.urlopen(
        urllib.request.Request(_ARXIV_API.format(arxiv_id), headers={"User-Agent": ua}), timeout=30
    ).read()
    ns = {"a": "http://www.w3.org/2005/Atom"}
    e = ET.fromstring(xml).find("a:entry", ns)
    if e is None:
        raise ValueError(f"arXiv id not found: {arxiv_id}")
    title = " ".join(e.find("a:title", ns).text.split())
    abstract = " ".join(e.find("a:summary", ns).text.split())
    authors = tuple(a.find("a:name", ns).text for a in e.findall("a:author", ns))
    work.mkdir(parents=True, exist_ok=True)
    pdf = work / f"{arxiv_id}.pdf"
    urllib.request.urlretrieve(f"https://arxiv.org/pdf/{arxiv_id}", pdf)
    return Paper(arxiv_id, title, authors, abstract, str(pdf))


# Narration from the abstract: a hook, the top claims and an outro, every line from the paper
def auto_script(paper: Paper) -> list[Segment]:
    claims = build_claims(paper.item, max_claims=4)
    short = paper.title.split(":")[0].strip()
    segs = [Segment(f"Paper of the day. {short}. {claims[0].text if claims else ''}".strip())]
    for c in claims[1:4]:
        segs.append(Segment(c.text))
    segs.append(Segment("Read the full paper on arXiv, linked below."))
    return segs


def _pil():
    from PIL import Image, ImageDraw, ImageFont

    return Image, ImageDraw, ImageFont


def _font(sz, bold=False):
    _, _, ImageFont = _pil()
    return ImageFont.truetype(f"{_DEJA}/DejaVuSans{'-Bold' if bold else ''}.ttf", sz)


def _gradient(w, h):
    Image, _, _ = _pil()
    top, m1, m2, bot = palette.GRADIENT
    stops = [(0.0, top), (0.4, m1), (0.72, m2), (1.0, bot)]
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        t = y / (h - 1)
        col = bot
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                f = (t - t0) / (t1 - t0) if t1 > t0 else 0
                col = tuple(int(c0[j] + (c1[j] - c0[j]) * f) for j in range(3))
                break
        for x in range(w):
            px[x, y] = col
    return img


def _wrap(draw, text, fnt, maxw):
    out, cur = [], ""
    for wd in text.split():
        t = f"{cur} {wd}".strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            out.append(cur)
            cur = wd
    if cur:
        out.append(cur)
    return out


# The largest image on page 1, usually the paper's logo or mascot, with a near-black
# background made see-through. None when there isn't one
def _extract_logo(doc):
    import numpy as np
    from PIL import Image

    best = None
    for img in doc[0].get_images(full=True):
        base = doc.extract_image(img[0])
        w, h = base.get("width", 0), base.get("height", 0)
        if w * h < 150000 or w * h > 2_500_000:
            continue
        if best is None or w * h > best[0]:
            best = (w * h, base)
    if not best:
        return None
    from io import BytesIO

    im = Image.open(BytesIO(best[1]["image"])).convert("RGBA")
    a = np.array(im)
    a[a[:, :, :3].sum(axis=2) < 48, 3] = 0
    return Image.fromarray(a)


# Renders cfg.figure_crop when it's set; otherwise finds the "Figure 1" caption and
# crops the space above it. None when neither works
def _find_figure(doc, cfg: ReelConfig):
    from PIL import Image

    if cfg.figure_crop:
        page = doc[0]
        r = page.rect
        x0, y0, x1, y1 = cfg.figure_crop
        clip = (
            r.x0 + x0 * r.width,
            r.y0 + y0 * r.height,
            r.x0 + x1 * r.width,
            r.y0 + y1 * r.height,
        )
        pix = page.get_pixmap(dpi=300, clip=clip)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    # The figure is the gap between the "Figure 1:" caption block and the nearest
    # text block above it
    for pno in range(min(4, doc.page_count)):
        page = doc[pno]
        r = page.rect
        blocks = [b for b in page.get_text("blocks") if b[4].strip()]
        cap = next(
            (
                b
                for b in blocks
                if b[4].lstrip().lower().startswith(("figure 1:", "figure 1 ", "figure 1."))
            ),
            None,
        )
        if cap is None:
            continue
        cx0, cy0 = cap[0], cap[1]
        # the block directly above the caption, in the same horizontal span
        above = [b for b in blocks if b[3] <= cy0 + 2 and b[2] > cx0 and b[0] < cap[2]]
        top = max(r.y0 + 30, (max((b[3] for b in above), default=r.y0)) + 10)
        # Too thin to be a figure
        if cy0 - top < 70:
            continue
        clip = (max(r.x0 + 20, cx0 - 20), top, min(r.x1 - 20, cap[2] + 20), cy0 - 6)
        pix = page.get_pixmap(dpi=300, clip=clip)
        if pix.width < 200 or pix.height < 110:
            continue
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    return None


def _intro_card(paper, doc, out):
    Image, ImageDraw, _ = _pil()
    img = _gradient(W, H)
    d = ImageDraw.Draw(img)
    y = 150
    d.text((MARGIN, y), "PAPER OF THE DAY", font=_font(40, True), fill=palette.SIGNAL)
    y += 74
    d.line([(MARGIN, y), (MARGIN + 140, y)], fill=palette.SIGNAL, width=5)
    y += 60
    for ln in _wrap(d, paper.title, _font(72, True), W - 2 * MARGIN)[:5]:
        d.text((MARGIN, y), ln, font=_font(72, True), fill=palette.INK)
        y += 88
    y += 24
    by = ", ".join(paper.authors[:4]) + (" et al." if len(paper.authors) > 4 else "")
    for ln in _wrap(d, by, _font(38), W - 2 * MARGIN)[:2]:
        d.text((MARGIN, y), ln, font=_font(38), fill=palette.MUTED)
        y += 52
    logo = _extract_logo(doc)
    if logo is not None:
        mw = 700
        mh = int(logo.height * mw / logo.width)
        logo = logo.resize((mw, mh))
        img.paste(logo, ((W - mw) // 2, H - mh - 160), logo)
    d.text((MARGIN, H - 96), "distillr", font=_font(34, True), fill=palette.MUTED)
    u = f"arxiv.org/abs/{paper.arxiv_id}"
    d.text(
        (W - MARGIN - d.textlength(u, font=_font(30)), H - 94),
        u,
        font=_font(30),
        fill=palette.MUTED,
    )
    img.save(out)


def _outro_card(paper, doc, out):
    Image, ImageDraw, _ = _pil()
    img = _gradient(W, H)
    d = ImageDraw.Draw(img)
    logo = _extract_logo(doc)
    top = 360
    if logo is not None:
        mw = 400
        mh = int(logo.height * mw / logo.width)
        logo = logo.resize((mw, mh))
        img.paste(logo, ((W - mw) // 2, 320), logo)
        top = 320 + mh + 50
    y = top
    for ln in _wrap(d, "Read the full paper on arXiv.", _font(56, True), W - 2 * MARGIN):
        d.text(
            ((W - d.textlength(ln, font=_font(56, True))) / 2, y),
            ln,
            font=_font(56, True),
            fill=palette.INK,
        )
        y += 72
    y += 40
    aid = f"arXiv {paper.arxiv_id}"
    d.text(
        ((W - d.textlength(aid, font=_font(44, True))) / 2, y),
        aid,
        font=_font(44, True),
        fill=palette.SIGNAL,
    )
    d.text((MARGIN, H - 96), "distillr, paper of the day", font=_font(32, True), fill=palette.MUTED)
    img.save(out)


def _figure_card(fig, cfg: ReelConfig, out) -> bool:
    if fig is None:
        return False
    Image, ImageDraw, _ = _pil()
    img = _gradient(W, H)
    d = ImageDraw.Draw(img)
    y = 300
    d.text((MARGIN, y), "WHAT IT SHOWS", font=_font(38, True), fill=palette.SIGNAL)
    y += 70
    head = cfg.figure_headline or "The result, straight from the paper."
    for ln in _wrap(d, head, _font(52, True), W - 2 * MARGIN):
        d.text((MARGIN, y), ln, font=_font(52, True), fill=palette.INK)
        y += 66
    y += 44
    cw = W - 2 * MARGIN
    ch = int(fig.height * cw / fig.width)
    ch = min(ch, 900)
    card = Image.new("RGB", (cw + 40, ch + 40), (245, 247, 251))
    card.paste(fig.resize((cw, ch)), (20, 20))
    img.paste(card, (MARGIN - 20, y))
    yc = y + ch + 70
    if cfg.figure_callout:
        for ln in _wrap(d, cfg.figure_callout, _font(36, True), W - 2 * MARGIN):
            d.text((MARGIN, yc), ln, font=_font(36, True), fill=palette.SIGNAL)
            yc += 48
    img.save(out)
    return True


def _page_stack(doc, out, n=2):
    from PIL import Image

    imgs = []
    for i in range(min(n, doc.page_count)):
        pg = doc[i]
        zoom = W / pg.rect.width
        import fitz

        pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
        imgs.append(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
    th = sum(im.height for im in imgs)
    stack = Image.new("RGB", (W, th), (255, 255, 255))
    yy = 0
    for im in imgs:
        stack.paste(im, (0, yy))
        yy += im.height
    stack.save(out)


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed:\n" + r.stderr[-1000:])


def _tts(text, voice, rate, out) -> float:
    _run(["edge-tts", "--voice", voice, "--rate", rate, "--text", text, "--write-media", str(out)])
    dur = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(out),
        ],
        capture_output=True,
        text=True,
    ).stdout.strip()
    return float(dur)


def _still(img, dur, out, z_to=1.08):
    frames = max(1, round(dur * FPS))
    vf = (
        f"scale=1300:-1,zoompan=z='min(zoom+{(z_to - 1) / frames:.6f},{z_to})':d={frames}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},format=yuv420p"
    )
    _run(
        [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(img),
            "-t",
            f"{dur}",
            "-r",
            str(FPS),
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            str(out),
        ]
    )


def _scroll(img, dur, out):
    vf = f"scale={W}:-1,crop={W}:{H}:0:'(ih-{H})*min(1,t/{dur})',fps={FPS},format=yuv420p"
    _run(
        [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(img),
            "-t",
            f"{dur}",
            "-r",
            str(FPS),
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            str(out),
        ]
    )


def _ass(segs, durs, out):
    def t(s):
        return f"{int(s // 3600)}:{int((s % 3600) // 60):02d}:{s % 60:05.2f}"

    header = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, "
        "Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
        "Style: Cap,DejaVu Sans,46,&H00FFFFFF,&H00201510,&H96000000,1,3,4,0,2,90,90,235\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines, tstart = [], 0.0
    for seg in segs:
        dur = durs[id(seg)]
        disp = seg.caption or re.sub(r"\b([A-Z]) (?=[A-Z]\b)", r"\1", seg.text)
        words = disp.split()
        cues = [" ".join(words[i : i + 7]) for i in range(0, len(words), 7)] or [disp]
        step = dur / len(cues)
        for i, c in enumerate(cues):
            lines.append(
                f"Dialogue: 0,{t(tstart + i * step)},{t(tstart + (i + 1) * step)},Cap,,0,0,0,,{c}"
            )
        tstart += dur
    Path(out).write_text(header + "\n".join(lines) + "\n")


def render_paper_reel(
    paper: Paper,
    out_path: str,
    script: list[Segment] | None = None,
    cfg: ReelConfig | None = None,
    work: str | None = None,
) -> str:
    import fitz

    cfg = cfg or ReelConfig()
    work = Path(work or (Path(paper.pdf_path).parent / "reel_work"))
    work.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(paper.pdf_path)
    segs = script or auto_script(paper)

    # narration
    durs, audio_files = {}, []
    for i, seg in enumerate(segs):
        af = work / f"a{i}.mp3"
        durs[id(seg)] = _tts(seg.text, cfg.voice, cfg.rate, af)
        audio_files.append(af)

    # assets
    _intro_card(paper, doc, work / "intro.png")
    _outro_card(paper, doc, work / "outro.png")
    _page_stack(doc, work / "stack.png")
    fig = _find_figure(doc, cfg)
    has_fig = _figure_card(fig, cfg, work / "figure.png")

    # visual timeline mirrors the audio order: [intro][middle=scroll][figure?][outro]
    intro_d = durs[id(segs[0])]
    outro_d = durs[id(segs[-1])]
    mid = segs[1:-1]
    fig_seg = mid[-1] if (has_fig and mid) else None
    scroll_segs = mid[:-1] if fig_seg else mid
    scroll_d = sum(durs[id(s)] for s in scroll_segs) or 0.1

    clips = []
    _still(work / "intro.png", intro_d, work / "c_intro.mp4")
    clips.append("c_intro.mp4")
    _scroll(work / "stack.png", scroll_d, work / "c_scroll.mp4")
    clips.append("c_scroll.mp4")
    if fig_seg:
        _still(work / "figure.png", durs[id(fig_seg)], work / "c_figure.mp4", z_to=1.06)
        clips.append("c_figure.mp4")
    _still(work / "outro.png", outro_d, work / "c_outro.mp4", z_to=1.05)
    clips.append("c_outro.mp4")

    (work / "v.txt").write_text("".join(f"file '{c}'\n" for c in clips))
    _run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(work / "v.txt"),
            "-c",
            "copy",
            str(work / "video.mp4"),
        ]
    )
    (work / "a.txt").write_text("".join(f"file '{af.name}'\n" for af in audio_files))
    _run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(work / "a.txt"),
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            str(work / "narration.m4a"),
        ]
    )
    _ass(segs, durs, work / "captions.ass")
    _run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(work / "video.mp4"),
            "-i",
            str(work / "narration.m4a"),
            "-vf",
            f"ass={work / 'captions.ass'}:fontsdir={_DEJA}",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "22",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-shortest",
            str(out_path),
        ]
    )
    return out_path


def render_from_arxiv(
    arxiv_id: str,
    out_path: str,
    work: str | None = None,
    script_path: str | None = None,
    cfg: ReelConfig | None = None,
) -> str:
    work = Path(work or f"out/reel_{arxiv_id.split('/')[-1]}")
    paper = fetch_arxiv(arxiv_id, work)
    script = None
    if script_path:
        raw = json.loads(Path(script_path).read_text())
        cfg = cfg or ReelConfig()
        cfg.voice = raw.get("voice", cfg.voice)
        cfg.rate = raw.get("rate", cfg.rate)
        cfg.figure_headline = raw.get("figure_headline", cfg.figure_headline)
        cfg.figure_callout = raw.get("figure_callout", cfg.figure_callout)
        if raw.get("figure_crop"):
            cfg.figure_crop = tuple(raw["figure_crop"])
        script = [Segment(s["text"], s.get("caption", "")) for s in raw["segments"]]
    return render_paper_reel(paper, out_path, script=script, cfg=cfg, work=str(work))
