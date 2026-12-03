# Every field can be set with DISTILLR_<FIELD> in the environment or a .env file, and
# the defaults need no keys and no model, so a fresh checkout runs with no setup

from __future__ import annotations

import os
from dataclasses import dataclass, fields
from pathlib import Path


def _split(value: str) -> tuple[str, ...]:
    return tuple(v.strip() for v in value.replace("\n", ",").split(",") if v.strip())


@dataclass
class Config:
    # What to pull
    sources: tuple[str, ...] = ("arxiv", "huggingface", "hackernews", "github")
    # paper_of_the_day, project_of_the_day or news_of_the_day
    series: str = "paper_of_the_day"
    arxiv_categories: tuple[str, ...] = ("cs.AI", "cs.LG", "cs.CL", "cs.CR")
    # Empty means any language
    github_language: str = ""
    # Any Atom or RSS feed, such as IEEE Xplore alerts, journals or blogs
    rss_feeds: tuple[str, ...] = ()
    topics: tuple[str, ...] = (
        "agent",
        "llm",
        "reasoning",
        "security",
        "retrieval",
        "evaluation",
    )
    max_items_per_source: int = 40
    # Length of the "also worth a look" list
    also_count: int = 4

    # How to distill: auto, ollama, claude-code, openai or extractive
    backend: str = "auto"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    openai_api_key: str = ""
    # The Claude Code CLI, run headless with -p
    claude_code_bin: str = "claude"
    # Adds the "how you'd approach it" section
    with_solution: bool = True

    # Where it goes: any mix of stdout, file and discord
    deliver: tuple[str, ...] = ("stdout",)
    out_dir: str = "out"
    discord_webhook_url: str = ""
    render_card: bool = False
    # The mp4 needs ffmpeg
    render_video: bool = False
    # Optional handle stamped on the card and video, like "@yourhandle"
    watermark: str = ""

    # Network
    http_timeout: int = 20
    user_agent: str = "distillr/0.1 (+https://github.com/JKSNS/distillr)"

    @classmethod
    def load(cls, env_file: str | os.PathLike | None = ".env") -> Config:
        env = _read_env_file(env_file)
        merged = {**env, **os.environ}
        cfg = cls()
        for f in fields(cls):
            key = f"DISTILLR_{f.name.upper()}"
            if key not in merged:
                continue
            raw = merged[key]
            if f.type == "tuple[str, ...]" or isinstance(getattr(cfg, f.name), tuple):
                setattr(cfg, f.name, _split(raw))
            elif isinstance(getattr(cfg, f.name), bool):
                setattr(cfg, f.name, raw.strip().lower() in ("1", "true", "yes", "on"))
            elif isinstance(getattr(cfg, f.name), int):
                setattr(cfg, f.name, int(raw))
            else:
                setattr(cfg, f.name, raw)
        return cfg

    def summary(self) -> str:
        return (
            f"series={self.series} sources={','.join(self.sources)} "
            f"backend={self.backend} deliver={','.join(self.deliver)}"
        )


def _read_env_file(path: str | os.PathLike | None) -> dict[str, str]:
    if not path:
        return {}
    p = Path(path)
    if not p.is_file():
        return {}
    out: dict[str, str] = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        val = val.strip().strip('"').strip("'")
        out[key.strip()] = val
    return out
