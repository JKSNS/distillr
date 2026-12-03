# Posts to a Discord webhook, so there's no bot to run. A rendered card goes as an
# attachment; otherwise the markdown is the message, trimmed under Discord's 2000 characters

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from ..config import Config
from ..models import Digest

_LIMIT = 1900


def deliver_discord(digest: Digest, cfg: Config) -> str:
    url = cfg.discord_webhook_url
    if not url:
        return "skipped: DISTILLR_DISCORD_WEBHOOK_URL not set"

    body = digest.markdown()
    if len(body) > _LIMIT:
        body = body[:_LIMIT].rsplit("\n", 1)[0] + f"\n\n... {digest.lead.url}"

    card_path = None
    if cfg.render_card or cfg.render_video:
        card_path = _maybe_card(digest, cfg)

    if card_path and card_path.is_file():
        return _post_multipart(url, body, card_path, cfg)
    return _post_json(url, body, cfg)


def _maybe_card(digest: Digest, cfg: Config) -> Path | None:
    from ..render import render_card

    out = Path(cfg.out_dir) / digest.generated_at[:10]
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{digest.series}-{digest.content_id}.png"
    if not path.is_file():
        render_card(digest, path, watermark=cfg.watermark)
    return path


def _post_json(url: str, content: str, cfg: Config) -> str:
    data = json.dumps({"content": content}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=cfg.http_timeout) as resp:
        return f"posted (HTTP {resp.status})"


def _post_multipart(url: str, content: str, file_path: Path, cfg: Config) -> str:
    boundary = "----distillrboundary7f3a2b"
    payload = json.dumps({"content": content})
    parts: list[bytes] = []
    parts.append(f"--{boundary}\r\n".encode())
    parts.append(b'Content-Disposition: form-data; name="payload_json"\r\n')
    parts.append(b"Content-Type: application/json\r\n\r\n")
    parts.append(payload.encode() + b"\r\n")
    parts.append(f"--{boundary}\r\n".encode())
    parts.append(f'Content-Disposition: form-data; name="files[0]"; filename="{file_path.name}"\r\n'.encode())
    parts.append(b"Content-Type: image/png\r\n\r\n")
    parts.append(file_path.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    data = b"".join(parts)

    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=max(cfg.http_timeout, 60)) as resp:
        return f"posted with card (HTTP {resp.status})"
