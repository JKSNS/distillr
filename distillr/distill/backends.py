# Each backend turns grounded claims into (narrative, solution) prose. auto tries
# ollama, claude-code and openai in turn and falls back to extractive, which needs no model
# A backend that errors, times out, answers with nothing or prints a login prompt counts as
# failed, and auto moves on to the next one

from __future__ import annotations

import json
import shutil
import subprocess
import urllib.error
import urllib.request

from ..config import Config
from ..models import Claim, Item
from .prompts import narrative_prompt, solution_prompt


class BackendError(RuntimeError):
    pass


# What a CLI prints instead of an answer when it isn't signed in
_AUTH_NOTICES = ("not logged in", "please run /login", "invalid api key")


def _is_auth_notice(text: str) -> bool:
    low = text.lower()
    return len(text) < 300 and any(notice in low for notice in _AUTH_NOTICES)


def _first_line(text: str) -> str:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return lines[0][:200] if lines else "no output"


class Backend:
    name = "base"

    def available(self, cfg: Config) -> bool:  # pragma: no cover
        return True

    def generate(self, item: Item, claims: list[Claim], cfg: Config) -> tuple[str, str]:
        raise NotImplementedError

    def _complete(self, prompt: str, cfg: Config) -> str:  # pragma: no cover
        raise NotImplementedError


# No model: the same claims always give the same prose
class ExtractiveBackend(Backend):
    name = "extractive"

    def generate(self, item: Item, claims: list[Claim], cfg: Config) -> tuple[str, str]:
        if not claims:
            return "", ""
        lead = claims[0].text
        rest = " ".join(c.text for c in claims[1:3])
        narrative = f"{lead} {rest}".strip()
        solution = ""
        if cfg.with_solution:
            steps = [
                f"Read the source directly: {item.url}",
                "Restate the core claim in one sentence and identify the smallest reproducible unit.",
                "Pull the code or data if the source links it; otherwise reproduce the setup from the described method.",
                "Define a pass/fail check up front, the metric or behavior that would confirm it worked.",
            ]
            solution = "\n".join(f"- {s}" for s in steps)
        return narrative, solution


# A backend that asks a model for each piece of prose and checks every answer
class ModelBackend(Backend):
    def generate(self, item: Item, claims: list[Claim], cfg: Config) -> tuple[str, str]:
        narrative = self._answer(narrative_prompt(item, claims), cfg)
        solution = self._answer(solution_prompt(item, claims), cfg) if cfg.with_solution else ""
        return narrative, solution

    def _answer(self, prompt: str, cfg: Config) -> str:
        try:
            text = self._complete(prompt, cfg)
        except BackendError:
            raise
        except (OSError, ValueError, KeyError, IndexError, TypeError,
                subprocess.TimeoutExpired) as exc:
            raise BackendError(f"{self.name}: {type(exc).__name__}: {exc}") from exc
        text = (text or "").strip()
        if not text:
            raise BackendError(f"{self.name}: empty answer")
        if _is_auth_notice(text):
            raise BackendError(f"{self.name}: {_first_line(text)}")
        return text


class OllamaBackend(ModelBackend):
    name = "ollama"

    def available(self, cfg: Config) -> bool:
        try:
            req = urllib.request.Request(f"{cfg.ollama_url}/api/tags")
            with urllib.request.urlopen(req, timeout=3):
                return True
        except (urllib.error.URLError, OSError):
            return False

    def _complete(self, prompt: str, cfg: Config) -> str:
        body = json.dumps({"model": cfg.ollama_model, "prompt": prompt, "stream": False}).encode()
        req = urllib.request.Request(
            f"{cfg.ollama_url}/api/generate",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=max(cfg.http_timeout, 120)) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        return (data.get("response") or "").strip()


# Runs the Claude Code CLI headless, as `claude -p <prompt>`
class ClaudeCodeBackend(ModelBackend):
    name = "claude-code"

    def available(self, cfg: Config) -> bool:
        return shutil.which(cfg.claude_code_bin) is not None

    def _complete(self, prompt: str, cfg: Config) -> str:
        proc = subprocess.run(
            [cfg.claude_code_bin, "-p", prompt],
            capture_output=True,
            text=True,
            timeout=180,
        )
        if proc.returncode != 0:
            raise BackendError(
                f"{self.name}: exited {proc.returncode}: {_first_line(proc.stderr or proc.stdout)}"
            )
        return proc.stdout


# Any OpenAI-compatible /chat/completions endpoint
class OpenAIBackend(ModelBackend):
    name = "openai"

    def available(self, cfg: Config) -> bool:
        return bool(cfg.openai_api_key)

    def _complete(self, prompt: str, cfg: Config) -> str:
        body = json.dumps(
            {
                "model": cfg.openai_model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
            }
        ).encode()
        req = urllib.request.Request(
            f"{cfg.openai_base_url.rstrip('/')}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {cfg.openai_api_key}",
            },
        )
        with urllib.request.urlopen(req, timeout=max(cfg.http_timeout, 120)) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        return data["choices"][0]["message"]["content"].strip()


_BACKENDS: dict[str, Backend] = {
    b.name: b for b in (ExtractiveBackend(), OllamaBackend(), ClaudeCodeBackend(), OpenAIBackend())
}
_AUTO_ORDER = ("ollama", "claude-code", "openai", "extractive")


def get_backend(name: str) -> Backend:
    if name not in _BACKENDS:
        raise KeyError(f"unknown backend {name!r}; known: {', '.join(_BACKENDS)}")
    return _BACKENDS[name]


def resolve_backend(cfg: Config) -> Backend:
    if cfg.backend != "auto":
        return get_backend(cfg.backend)
    for name in _AUTO_ORDER:
        b = _BACKENDS[name]
        if b.available(cfg):
            return b
    return _BACKENDS["extractive"]


# Returns the backend that wrote the prose, the prose, and why each earlier backend was
# skipped. A pinned backend that fails raises BackendError instead of falling back
def write_prose(
    item: Item, claims: list[Claim], cfg: Config
) -> tuple[Backend, str, str, list[str]]:
    if cfg.backend != "auto":
        backend = get_backend(cfg.backend)
        narrative, solution = backend.generate(item, claims, cfg)
        return backend, narrative, solution, []
    failures: list[str] = []
    for name in _AUTO_ORDER:
        backend = _BACKENDS[name]
        if not backend.available(cfg):
            continue
        try:
            narrative, solution = backend.generate(item, claims, cfg)
        except BackendError as exc:
            failures.append(str(exc))
            continue
        return backend, narrative, solution, failures
    backend = _BACKENDS["extractive"]
    narrative, solution = backend.generate(item, claims, cfg)
    return backend, narrative, solution, failures
