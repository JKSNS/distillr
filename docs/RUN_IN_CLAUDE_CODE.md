# Run distillr with the Claude Code CLI

How to use the Claude Code CLI as distillr's prose backend, and how to schedule a daily run from Claude Code.

If you already have the Claude Code CLI installed and authenticated, distillr can shell out to it to write the briefing and walkthrough, with no separate API key wiring in distillr and no local model to host. The `claude-code` backend runs `claude -p "<prompt>"` in headless mode and captures stdout.

## Prerequisites

- The Claude Code CLI installed and on your `PATH` (the `claude` command).
- Signed in already (`claude` once, interactively, to complete auth).

Check it's reachable:

```sh
claude --version
```

## 1. Select the backend

In your `.env` (or as environment variables):

```sh
DISTILLR_BACKEND=claude-code
```

If the `claude` binary is under a different name or path, point at it:

```sh
DISTILLR_CLAUDE_CODE_BIN=/usr/local/bin/claude
```

## 2. Confirm distillr sees it

```sh
distillr backends
```

`claude-code` is `reachable` whenever the configured binary is found on `PATH`. Example:

```
  extractive   reachable
  ollama       unavailable
* claude-code  reachable
  openai       unavailable

auto would select: claude-code
```

Under `auto`, distillr tries `ollama` first, then `claude-code`, then `openai`, then falls back to `extractive`. Setting `DISTILLR_BACKEND=claude-code` pins it.

## 3. Run it

```sh
distillr preview            # build + print, deliver nothing
distillr run                # build + deliver per your config
```

### How the backend calls Claude Code

For each digest, distillr invokes the CLI twice in headless `-p` (print) mode: once for the briefing, once for the walkthrough:

```sh
claude -p "<grounded prompt built from the source text>"
```

Headless `-p` runs the prompt to completion, prints the model's text to stdout, and exits. distillr captures that stdout as the prose. Each call has a 180-second timeout. The prompts are built only from the trusted source text (the paper abstract, the repo description), so the model rephrases and explains grounded facts rather than inventing them.

## Run it daily from Claude Code's scheduler

Claude Code's `/schedule` skill runs a slash command or prompt on a cron schedule as a background agent. Use it to fire `distillr run` every morning.

From an interactive Claude Code session:

```
/schedule
```

Then describe the routine, for example:

> Every day at 07:00, cd into ~/distillr and run `distillr run --deliver discord`. Report the status line it prints.

That registers a cron-scheduled agent (`0 7 * * *`) that opens a session, runs the command, and posts the result. Because the agent already is Claude Code, you can leave `DISTILLR_BACKEND=claude-code`; the run reuses the same environment.

To manage routines:

```
/schedule list        # show scheduled routines
/schedule run <name>   # trigger one immediately to test it
```

If you'd rather schedule from the OS instead of Claude Code (plain cron or systemd), see [SCHEDULING.md](SCHEDULING.md).

## Notes

- The `claude-code` backend needs an interactive login completed once; it doesn't manage auth for you.
- If `claude` exits with an error, times out or prints a login prompt instead of an answer, distillr counts the backend as failed and says so on stderr. Under `auto` it moves on to the next backend and finally to `extractive`; with `DISTILLR_BACKEND=claude-code` the run stops with the error, so the login prompt never ends up in a digest.
- On any machine where no `claude` binary is present, use the `extractive` backend (no model) or `ollama`. See [SCHEDULING.md](SCHEDULING.md).
- distillr never calls a model to decide *what* the lead item is: ranking, selection, and the claim ledger are deterministic and model-free. The Claude Code backend only writes the prose on top.
