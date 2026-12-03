# A few seconds of slow push-in over the card, so a channel post moves instead of
# sitting still. Needs ffmpeg on PATH

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from ..models import Digest
from .card import render_card


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def render_video(
    digest: Digest,
    path: str | Path,
    watermark: str = "",
    seconds: int = 6,
    fps: int = 30,
) -> Path:
    if not has_ffmpeg():
        raise RuntimeError("rendering video needs ffmpeg on PATH")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        card_png = Path(tmp) / "card.png"
        render_card(digest, card_png, watermark=watermark)
        frames = seconds * fps
        # Upscaling before zoompan keeps the slow push-in smooth
        vf = (
            "scale=1600:-1,"
            f"zoompan=z='min(zoom+0.0008,1.15)':d={frames}:"
            "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1350:fps={fps},"
            "format=yuv420p"
        ).replace("{fps}", str(fps))
        cmd = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(card_png),
            "-t",
            str(seconds),
            "-r",
            str(fps),
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg failed: {proc.stderr[-500:]}")
    return path
