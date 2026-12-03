# Writes the markdown, plus the card and mp4 when enabled, to out_dir/<date>/ named
# by content id, so a daily run never overwrites an earlier one

from __future__ import annotations

from pathlib import Path

from ..config import Config
from ..models import Digest


def deliver_file(digest: Digest, cfg: Config) -> str:
    day = digest.generated_at[:10]
    out = Path(cfg.out_dir) / day
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{digest.series}-{digest.content_id}"

    md_path = out / f"{stem}.md"
    md_path.write_text(digest.markdown(), encoding="utf-8")
    written = [str(md_path)]

    if cfg.render_card or cfg.render_video:
        from ..render import render_card

        card_path = out / f"{stem}.png"
        render_card(digest, card_path, watermark=cfg.watermark)
        written.append(str(card_path))

    if cfg.render_video:
        from ..render import render_video

        video_path = out / f"{stem}.mp4"
        render_video(digest, video_path, watermark=cfg.watermark)
        written.append(str(video_path))

    return f"wrote {len(written)} file(s) to {out}"
