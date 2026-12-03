# A fake `claude` on disk stands in for the Claude Code CLI, so these run offline and
# never touch a real account

import os
import stat

import pytest

from distillr import sources
from distillr.cli import main
from distillr.config import Config
from distillr.pipeline import build_digest

LOGGED_OUT = "Not logged in · Please run /login"


def _fake_claude(tmp_path, body, code):
    path = tmp_path / "claude"
    path.write_text(f"#!/bin/sh\nprintf '%s\\n' '{body}'\nexit {code}\n", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return str(path)


@pytest.fixture
def offline(monkeypatch, tmp_path, paper_item):
    # Nothing but the fake can answer: no Ollama on the discard port, no OpenAI key,
    # no .env file in the working directory, no DISTILLR_ settings from the caller
    for key in list(os.environ):
        if key.startswith("DISTILLR_"):
            monkeypatch.delenv(key)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(sources._REGISTRY, "fake", lambda cfg: [paper_item])
    monkeypatch.setenv("DISTILLR_SOURCES", "fake")
    monkeypatch.setenv("DISTILLR_OLLAMA_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("DISTILLR_OPENAI_API_KEY", "")
    return tmp_path


def _cfg(claude, backend="auto"):
    cfg = Config.load()
    cfg.claude_code_bin = claude
    cfg.backend = backend
    return cfg


@pytest.mark.parametrize("code", [1, 0])
def test_logged_out_claude_falls_through_to_extractive(offline, code):
    claude = _fake_claude(offline, LOGGED_OUT, code)
    digest, report = build_digest(_cfg(claude), with_report=True)
    md = digest.markdown()
    assert "Not logged in" not in md
    assert "/login" not in md
    assert digest.backend == "extractive"
    assert digest.narrative
    assert any("claude-code" in f and "Not logged in" in f for f in report.backend_failures)


def test_working_claude_still_writes_the_prose(offline):
    claude = _fake_claude(offline, "A short grounded briefing.", 0)
    digest, report = build_digest(_cfg(claude), with_report=True)
    assert digest.backend == "claude-code"
    assert digest.narrative == "A short grounded briefing."
    assert report.backend_failures == []


def test_cli_run_prints_a_clean_digest_and_says_why_it_fell_back(offline, monkeypatch, capsys):
    monkeypatch.setenv("DISTILLR_CLAUDE_CODE_BIN", _fake_claude(offline, LOGGED_OUT, 1))
    assert main(["run"]) == 0
    out, err = capsys.readouterr()
    assert "Not logged in" not in out
    assert "Paper of the Day" in out
    assert "skipped backend claude-code" in err
    assert "Not logged in" in err


def test_pinned_claude_that_fails_stops_without_a_digest(offline, monkeypatch, capsys):
    monkeypatch.setenv("DISTILLR_CLAUDE_CODE_BIN", _fake_claude(offline, LOGGED_OUT, 1))
    monkeypatch.setenv("DISTILLR_BACKEND", "claude-code")
    assert main(["run"]) == 2
    out, err = capsys.readouterr()
    assert out == ""
    assert "backend failed" in err
    assert "Not logged in" in err
