# A 1080x1350 PNG card: gradient with a soft glow, kicker, title, up to four bullets
# and an optional watermark

from __future__ import annotations

import math
from pathlib import Path

from ..models import Digest

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:  # pragma: no cover
    raise ImportError("rendering cards needs Pillow, `pip install distillr[media]` or `pip install Pillow`") from exc

from . import palette

_W, _H = 1080, 1350
_MARGIN = 90


def render_card(digest: Digest, path: str | Path, watermark: str = "") -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    img = _background(_W, _H)
    draw = ImageDraw.Draw(img)
    kicker, title, bullets = digest.card_text()

    f_kicker = _font(34, bold=True)
    f_title = _font(66, bold=True)
    f_body = _font(38)
    f_foot = _font(28)

    y = _MARGIN + 30
    draw.text((_MARGIN, y), kicker, font=f_kicker, fill=palette.SIGNAL)
    y += 70
    draw.line([(_MARGIN, y), (_MARGIN + 120, y)], fill=palette.SIGNAL, width=4)
    y += 50

    for line in _wrap(title, f_title, _W - 2 * _MARGIN, draw)[:4]:
        draw.text((_MARGIN, y), line, font=f_title, fill=palette.INK)
        y += 82
    y += 30

    for b in bullets:
        draw.ellipse([(_MARGIN, y + 16), (_MARGIN + 12, y + 28)], fill=palette.SIGNAL)
        for i, line in enumerate(_wrap(b, f_body, _W - 2 * _MARGIN - 40, draw)[:3]):
            draw.text((_MARGIN + 40, y), line, font=f_body, fill=palette.MUTED)
            y += 50
        y += 22

    foot_y = _H - _MARGIN - 20
    draw.line([(_MARGIN, foot_y - 24), (_W - _MARGIN, foot_y - 24)], fill=palette.RULE, width=2)
    footer = f"distillr | {digest.content_id} | {digest.generated_at[:10]}"
    draw.text((_MARGIN, foot_y), footer, font=f_foot, fill=palette.MUTED)
    if watermark:
        w = draw.textlength(watermark, font=f_foot)
        draw.text((_W - _MARGIN - w, foot_y), watermark, font=f_foot, fill=palette.MUTED)

    img.save(path)
    return path


def _background(w: int, h: int) -> Image.Image:
    top, mid1, mid2, bot = palette.GRADIENT
    img = Image.new("RGB", (w, h))
    px = img.load()
    stops = [(0.0, top), (0.4, mid1), (0.72, mid2), (1.0, bot)]
    for y in range(h):
        t = y / (h - 1)
        col = _lerp_stops(stops, t)
        for x in range(w):
            px[x, y] = col
    # soft radial glow near the upper-left, in the signal hue
    glow = Image.new("RGB", (w, h))
    gp = glow.load()
    cx, cy, r = w * 0.28, h * 0.22, h * 0.6
    sig = palette.SIGNAL
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            d = math.hypot(x - cx, y - cy) / r
            a = max(0.0, 1.0 - d) * 0.10
            base = px[x, y]
            c = tuple(int(base[i] + (sig[i] - base[i]) * a) for i in range(3))
            gp[x, y] = c
            gp[min(x + 1, w - 1), y] = c
            gp[x, min(y + 1, h - 1)] = c
    return glow


def _lerp_stops(stops, t):
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if t0 <= t <= t1:
            f = (t - t0) / (t1 - t0) if t1 > t0 else 0
            return tuple(int(c0[j] + (c1[j] - c0[j]) * f) for j in range(3))
    return stops[-1][1]


def _wrap(text: str, font, max_w: int, draw) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _font(size: int, bold: bool = False):
    candidates = [
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""),
        "Arial Bold.ttf" if bold else "Arial.ttf",
    ]
    for c in candidates:
        try:
            return ImageFont.truetype(c, size)
        except OSError:
            continue
    return ImageFont.load_default()
