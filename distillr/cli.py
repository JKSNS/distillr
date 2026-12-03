from __future__ import annotations

import argparse
import sys

from .config import Config
from .deliver import deliver
from .distill.backends import _BACKENDS, BackendError, resolve_backend
from .pipeline import NoContent, build_digest
from .sources import available as available_sources


def _apply_overrides(cfg: Config, args: argparse.Namespace) -> Config:
    for name in ("series", "backend", "out_dir", "discord_webhook_url", "watermark"):
        val = getattr(args, name, None)
        if val is not None:
            setattr(cfg, name, val)
    if args.sources:
        cfg.sources = tuple(args.sources.split(","))
    if args.deliver:
        cfg.deliver = tuple(args.deliver.split(","))
    if args.card:
        cfg.render_card = True
    if args.video:
        cfg.render_card = True
        cfg.render_video = True
    if args.no_solution:
        cfg.with_solution = False
    return cfg


def _cmd_run(args: argparse.Namespace, deliver_it: bool) -> int:
    cfg = _apply_overrides(Config.load(), args)
    try:
        digest, report = build_digest(cfg, with_report=True)
    except NoContent as exc:
        print(f"distillr: {exc}", file=sys.stderr)
        return 2
    except BackendError as exc:
        print(
            f"distillr: backend failed, {exc}. Fix it, or set DISTILLR_BACKEND=auto "
            "to fall back to the next backend",
            file=sys.stderr,
        )
        return 2
    for failure in report.backend_failures:
        sys.stderr.write(f"[distillr] skipped backend {failure}\n")
    if report.backend_failures:
        sys.stderr.write(f"[distillr] prose written by {report.backend}\n")

    if not deliver_it:
        print(digest.markdown())
        return 0

    results = deliver(digest, cfg)
    sys.stderr.write(
        f"[distillr] {cfg.summary()} | items={report.total_items} "
        f"| lead={digest.lead.source} | id={digest.content_id}\n"
    )
    for chan, res in results.items():
        sys.stderr.write(f"[distillr] deliver:{chan} -> {res}\n")
    if report.errors:
        for src, err in report.errors.items():
            sys.stderr.write(f"[distillr] source:{src} -> {err}\n")
    return 0


def _cmd_sources(_args) -> int:
    for name in available_sources():
        print(name)
    return 0


def _cmd_backends(_args) -> int:
    cfg = Config.load()
    chosen = resolve_backend(cfg).name
    for name, backend in _BACKENDS.items():
        mark = "*" if name == chosen else " "
        state = "reachable" if backend.available(cfg) else "unavailable"
        print(f"{mark} {name:<12} {state}")
    print(f"\nauto would select: {chosen}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="distillr", description="daily tech digest, self-hosted")
    sub = p.add_subparsers(dest="cmd", required=True)

    for cmd in ("run", "preview"):
        rp = sub.add_parser(cmd, help="build a digest" + ("" if cmd == "run" else " and print it"))
        rp.add_argument(
            "--series", choices=["paper_of_the_day", "project_of_the_day", "news_of_the_day"]
        )
        rp.add_argument("--sources", help="comma-separated source names")
        rp.add_argument("--backend", help="auto|ollama|claude-code|openai|extractive")
        rp.add_argument("--deliver", help="comma-separated: stdout,file,discord")
        rp.add_argument("--out-dir", dest="out_dir")
        rp.add_argument("--discord-webhook-url", dest="discord_webhook_url")
        rp.add_argument("--watermark")
        rp.add_argument("--card", action="store_true", help="render a PNG card")
        rp.add_argument("--video", action="store_true", help="render an mp4 (needs ffmpeg)")
        rp.add_argument(
            "--no-solution", action="store_true", help="omit the 'how you'd approach it' section"
        )

    sub.add_parser("sources", help="list available content sources")
    sub.add_parser("backends", help="show reachable model backends")

    pv = sub.add_parser(
        "paper-video", help="render a narrated paper-of-the-day reel from an arXiv id"
    )
    pv.add_argument("--arxiv", required=True, help="arXiv id, e.g. 2606.11182")
    pv.add_argument("--out", default="paper_of_the_day.mp4", help="output mp4 path")
    pv.add_argument(
        "--script", help="optional script JSON (voice, segments, figure crop and callout)"
    )
    pv.add_argument("--work", help="working directory for intermediate assets")
    pv.add_argument("--voice", help="edge-tts voice, e.g. en-US-AndrewNeural")

    sv = sub.add_parser(
        "solve-video", help="render a dev / algorithm solve-of-the-day reel from a spec"
    )
    sv.add_argument("--spec", required=True, help="solve spec JSON")
    sv.add_argument("--out", default="solve_of_the_day.mp4", help="output mp4 path")
    sv.add_argument("--work", help="working directory")

    cv = sub.add_parser("ctf-video", help="render a CTF solve-of-the-day reel from a spec")
    cv.add_argument("--spec", required=True, help="CTF spec JSON")
    cv.add_argument("--out", default="ctf_of_the_day.mp4", help="output mp4 path")
    cv.add_argument("--work", help="working directory")
    return p


def _cmd_spec_video(args, kind) -> int:
    mod = {"solve": "solve_video", "ctf": "ctf_video"}[kind]
    try:
        import importlib

        render = importlib.import_module(f".{mod}", "distillr").render_from_json
    except ImportError as exc:
        print(
            f"distillr: {kind}-video needs the [video] extra and ffmpeg on PATH: {exc}",
            file=sys.stderr,
        )
        return 2
    try:
        print(render(args.spec, args.out, work=args.work))
    except Exception as exc:
        print(f"distillr: {kind}-video failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_paper_video(args) -> int:
    try:
        from .paper_video import ReelConfig, render_from_arxiv
    except ImportError as exc:
        print(
            f"distillr: paper-video needs the [video] extra (PyMuPDF, edge-tts) and ffmpeg on PATH: {exc}",
            file=sys.stderr,
        )
        return 2
    cfg = ReelConfig()
    if args.voice:
        cfg.voice = args.voice
    try:
        out = render_from_arxiv(
            args.arxiv, args.out, work=args.work, script_path=args.script, cfg=cfg
        )
    except Exception as exc:
        print(f"distillr: paper-video failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(out)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "run":
        return _cmd_run(args, deliver_it=True)
    if args.cmd == "preview":
        return _cmd_run(args, deliver_it=False)
    if args.cmd == "sources":
        return _cmd_sources(args)
    if args.cmd == "backends":
        return _cmd_backends(args)
    if args.cmd == "paper-video":
        return _cmd_paper_video(args)
    if args.cmd == "solve-video":
        return _cmd_spec_video(args, "solve")
    if args.cmd == "ctf-video":
        return _cmd_spec_video(args, "ctf")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
