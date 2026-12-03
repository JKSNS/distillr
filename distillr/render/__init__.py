# The card needs Pillow and the video needs ffmpeg, so both load only when called

from __future__ import annotations

__all__ = ["render_card", "render_video"]


def render_card(*args, **kwargs):
    from .card import render_card as _f

    return _f(*args, **kwargs)


def render_video(*args, **kwargs):
    from .video import render_video as _f

    return _f(*args, **kwargs)
