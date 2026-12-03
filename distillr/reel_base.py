# The engine behind every reel. A reel is a list of clips, each one narration line over
# one card, and build_reel voices them, times each card to its line, burns in captions
# and muxes the audio. Pillow and numpy load lazily, so the text digest never needs them

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .render import palette

W, H = 1080, 1920
FPS = 30
MARGIN = 84
DEJA = "/usr/share/fonts/truetype/dejavu"


def _pil():
    from PIL import Image, ImageDraw, ImageFont

    return Image, ImageDraw, ImageFont


def font(sz: int, bold: bool = False):
    _, _, ImageFont = _pil()
    return ImageFont.truetype(f"{DEJA}/DejaVuSans{'-Bold' if bold else ''}.ttf", sz)


def mono(sz: int, bold: bool = False):
    _, _, ImageFont = _pil()
    return ImageFont.truetype(f"{DEJA}/DejaVuSansMono{'-Bold' if bold else ''}.ttf", sz)


def gradient(w: int = W, h: int = H):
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


# Makes a near-black background see-through, for logos lifted from a PDF
def key_black(rgba, thresh: int = 48):
    import numpy as np

    a = np.array(rgba.convert("RGBA"))
    a[a[:, :, :3].sum(axis=2) < thresh, 3] = 0
    from PIL import Image

    return Image.fromarray(a)


def wrap(draw, text: str, fnt, maxw: int):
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


# Card builders, each returning the path of the PNG it saved
def _kicker(d, y: int, text: str) -> int:
    d.text((MARGIN, y), text, font=font(38, True), fill=palette.SIGNAL)
    y += 66
    d.line([(MARGIN, y), (MARGIN + 130, y)], fill=palette.SIGNAL, width=5)
    return y + 46


def _footer(d):
    d.text((MARGIN, H - 96), "distillr", font=font(32, True), fill=palette.MUTED)


def title_card(out, kicker, title, sub_lines=None, logo=None, footer_right=""):
    _, ImageDraw, _ = _pil()
    img = gradient()
    d = ImageDraw.Draw(img)
    y = _kicker(d, 150, kicker)
    for ln in wrap(d, title, font(72, True), W - 2 * MARGIN)[:5]:
        d.text((MARGIN, y), ln, font=font(72, True), fill=palette.INK)
        y += 88
    y += 24
    for s in sub_lines or []:
        for ln in wrap(d, s, font(38), W - 2 * MARGIN)[:2]:
            d.text((MARGIN, y), ln, font=font(38), fill=palette.MUTED)
            y += 52
    if logo is not None:
        mw = 680
        mh = int(logo.height * mw / logo.width)
        logo = logo.resize((mw, mh))
        img.paste(logo, ((W - mw) // 2, H - mh - 150), logo)
    _footer(d)
    if footer_right:
        d.text(
            (W - MARGIN - d.textlength(footer_right, font=font(30)), H - 94),
            footer_right,
            font=font(30),
            fill=palette.MUTED,
        )
    img.save(out)
    return out


def section_card(out, kicker, headline, body_lines=None):
    _, ImageDraw, _ = _pil()
    img = gradient()
    d = ImageDraw.Draw(img)
    y = _kicker(d, 300, kicker)
    for ln in wrap(d, headline, font(60, True), W - 2 * MARGIN):
        d.text((MARGIN, y), ln, font=font(60, True), fill=palette.INK)
        y += 76
    y += 40
    for b in body_lines or []:
        d.ellipse([(MARGIN, y + 18), (MARGIN + 13, y + 31)], fill=palette.SIGNAL)
        for i, ln in enumerate(wrap(d, b, font(40), W - 2 * MARGIN - 44)):
            d.text((MARGIN + 44, y), ln, font=font(40), fill=palette.MUTED)
            y += 54
        y += 20
    _footer(d)
    img.save(out)
    return out


def big_card(out, kicker, big_text, sub=""):
    _, ImageDraw, _ = _pil()
    img = gradient()
    d = ImageDraw.Draw(img)
    _kicker(d, 360, kicker)
    fnt = font(96, True)
    lines = wrap(d, big_text, fnt, W - 2 * MARGIN)
    total = len(lines) * 116
    y = (H - total) // 2 - 40
    for ln in lines:
        d.text(((W - d.textlength(ln, font=fnt)) / 2, y), ln, font=fnt, fill=palette.SIGNAL)
        y += 116
    if sub:
        for ln in wrap(d, sub, font(42), W - 2 * MARGIN):
            d.text(
                ((W - d.textlength(ln, font=font(42))) / 2, y + 20),
                ln,
                font=font(42),
                fill=palette.MUTED,
            )
            y += 54
    _footer(d)
    img.save(out)
    return out


def feature_card(out, kicker, headline, image, callout=""):
    Image, ImageDraw, _ = _pil()
    img = gradient()
    d = ImageDraw.Draw(img)
    y = _kicker(d, 260, kicker)
    for ln in wrap(d, headline, font(54, True), W - 2 * MARGIN):
        d.text((MARGIN, y), ln, font=font(54, True), fill=palette.INK)
        y += 66
    y += 40
    cw = W - 2 * MARGIN
    ch = min(int(image.height * cw / image.width), 940)
    card = Image.new("RGB", (cw + 40, ch + 40), (245, 247, 251))
    card.paste(image.resize((cw, ch)), (20, 20))
    img.paste(card, (MARGIN - 20, y))
    yc = y + ch + 66
    if callout:
        for ln in wrap(d, callout, font(36, True), W - 2 * MARGIN):
            d.text((MARGIN, yc), ln, font=font(36, True), fill=palette.SIGNAL)
            yc += 48
    _footer(d)
    img.save(out)
    return out


_KW = {
    "def",
    "return",
    "for",
    "while",
    "if",
    "elif",
    "else",
    "in",
    "not",
    "and",
    "or",
    "import",
    "from",
    "class",
    "with",
    "as",
    "yield",
    "lambda",
    "None",
    "True",
    "False",
    "break",
    "continue",
    "int",
    "range",
    "len",
    "max",
    "min",
    "sum",
    "print",
}


# The largest mono size up to base at which the widest line fits inner_w
def _fit_mono(lines, inner_w: int, base: int, floor: int = 22):
    longest = max((len(ln) for ln in lines), default=1)
    # A DejaVu Sans Mono glyph is about 0.602 of the point size wide
    size = min(base, int(inner_w / (longest * 0.602)))
    return max(floor, size)


def code_card(out, kicker, filename, code, max_lines=18):
    Image, ImageDraw, _ = _pil()
    img = gradient()
    d = ImageDraw.Draw(img)
    y = _kicker(d, 200, kicker)
    d.text((MARGIN, y), filename, font=mono(34, True), fill=palette.MUTED)
    y += 66
    # code panel
    lines = code.replace("\t", "    ").split("\n")[:max_lines]
    pw = W - 2 * (MARGIN - 24)
    fs = _fit_mono(lines, pw - 56, 34)
    fm = mono(fs)
    lh = int(fs * 1.34)
    panel_h = lh * len(lines) + 56
    panel = Image.new("RGB", (pw, panel_h), (16, 20, 34))
    pd = ImageDraw.Draw(panel)
    yy = 28
    green = palette.SIGNAL
    strc = (232, 200, 120)
    com = (110, 122, 150)
    for ln in lines:
        xx = 28
        stripped = ln.strip()
        if stripped.startswith("#"):
            pd.text((xx, yy), ln, font=fm, fill=com)
        else:
            for tok in re.split(r"(\s+|[(),:\[\]{}=+\-*/<>.])", ln):
                if not tok:
                    continue
                if re.match(r'^".*"$|^\'.*\'$', tok):
                    col = strc
                elif tok in _KW:
                    col = green
                else:
                    col = palette.INK
                pd.text((xx, yy), tok, font=fm, fill=col)
                xx += pd.textlength(tok, font=fm)
        yy += lh
    img.paste(panel, (MARGIN - 24, y))
    _footer(d)
    img.save(out)
    return out


# A step card: kicker, a short headline, and a terminal or code panel below
def terminal_card(out, kicker, headline, code, max_lines=14):
    Image, ImageDraw, _ = _pil()
    img = gradient()
    d = ImageDraw.Draw(img)
    y = _kicker(d, 180, kicker)
    for ln in wrap(d, headline, font(46, True), W - 2 * MARGIN)[:3]:
        d.text((MARGIN, y), ln, font=font(46, True), fill=palette.INK)
        y += 58
    y += 34
    rows = code.replace("\t", "    ").split("\n")[:max_lines]
    pw = W - 2 * (MARGIN - 24)
    fs = _fit_mono(rows, pw - 56, 32)
    fm = mono(fs)
    lh = int(fs * 1.36)
    panel = Image.new("RGB", (pw, lh * len(rows) + 52), (14, 18, 30))
    pd = ImageDraw.Draw(panel)
    yy = 26
    for ln in rows:
        s = ln.lstrip()
        if s.startswith(("$", "#!")) or ln.startswith("# "):
            col = palette.SIGNAL
        elif s.startswith(("//", ";", "/*", "*")):
            col = (110, 122, 150)
        else:
            col = palette.INK
        pd.text((28, yy), ln, font=fm, fill=col)
        yy += lh
    img.paste(panel, (MARGIN - 24, y))
    _footer(d)
    img.save(out)
    return out


# Clips and assembly
@dataclass
class Clip:
    # Renders the card PNG, or a tall PNG when the clip scrolls
    build_visual: Callable[[Path], Path]
    narration: str
    caption: str = ""
    # (start, end) as fractions of the image height; scrolls instead of pushing in
    scroll: tuple[float, float] | None = None
    z_to: float = 1.08


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(
            "ffmpeg/edge-tts failed:\n" + " ".join(map(str, cmd))[:200] + "\n" + r.stderr[-900:]
        )


def tts(text, voice, rate, out) -> float:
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


def _still(img, dur, out, z_to):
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


def _scroll(img, dur, out, y0, y1):
    from PIL import Image

    ih = Image.open(img).height
    top0 = int((ih - H) * y0)
    top1 = int((ih - H) * y1)
    vf = f"scale={W}:-1,crop={W}:{H}:0:'{top0}+({top1 - top0})*min(1,t/{dur})',fps={FPS},format=yuv420p"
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


def _ass(clips, durs, out):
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
    for clip, dur in zip(clips, durs):
        disp = clip.caption or re.sub(r"\b([A-Z]) (?=[A-Z]\b)", r"\1", clip.narration)
        words = disp.split()
        cues = [" ".join(words[i : i + 7]) for i in range(0, len(words), 7)] or [disp]
        step = dur / len(cues)
        for i, c in enumerate(cues):
            c = c.replace("{", "(").replace("}", ")")
            lines.append(
                f"Dialogue: 0,{t(tstart + i * step)},{t(tstart + (i + 1) * step)},Cap,,0,0,0,,{c}"
            )
        tstart += dur
    Path(out).write_text(header + "\n".join(lines) + "\n")


def build_reel(
    clips: list[Clip],
    out_path: str,
    voice: str = "en-US-AndrewNeural",
    rate: str = "+8%",
    work: str | None = None,
) -> str:
    work = Path(work or "reel_work")
    work.mkdir(parents=True, exist_ok=True)
    durs, afiles, vfiles = [], [], []
    for i, clip in enumerate(clips):
        af = work / f"a{i}.mp3"
        durs.append(tts(clip.narration, voice, rate, af))
        afiles.append(af)
    for i, (clip, dur) in enumerate(zip(clips, durs)):
        vis = clip.build_visual(work / f"v{i}.png")
        vc = work / f"c{i}.mp4"
        if clip.scroll:
            _scroll(vis, dur, vc, clip.scroll[0], clip.scroll[1])
        else:
            _still(vis, dur, vc, clip.z_to)
        vfiles.append(vc)
    (work / "v.txt").write_text("".join(f"file '{p.name}'\n" for p in vfiles))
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
    (work / "a.txt").write_text("".join(f"file '{p.name}'\n" for p in afiles))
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
    _ass(clips, durs, work / "captions.ass")
    _run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(work / "video.mp4"),
            "-i",
            str(work / "narration.m4a"),
            "-vf",
            f"ass={work / 'captions.ass'}:fontsdir={DEJA}",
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
