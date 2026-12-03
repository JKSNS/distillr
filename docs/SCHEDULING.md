# Scheduling distillr

Three ways to run distillr once a day: plain cron, a systemd service and timer, and Claude Code's `/schedule`. Pick one.

All of them run the same command (`distillr run`) with whatever `--deliver` channels you want. Configure sources, backend, and delivery in a `.env` file (see [../.env.example](../.env.example)) or via `DISTILLR_*` environment variables.

## 1. Plain cron

Use the wrapper script in [../examples/cron/run-daily.sh](../examples/cron/run-daily.sh), which `cd`s into the repo, loads `.env`, and runs distillr with logging. Make it executable and add a crontab line:

```sh
chmod +x ~/distillr/examples/cron/run-daily.sh
crontab -e
```

Add (runs daily at 07:00; see [../examples/cron/distillr.cron](../examples/cron/distillr.cron)):

```cron
0 7 * * * ~/distillr/examples/cron/run-daily.sh >> ~/distillr/run.log 2>&1
```

## 2. systemd service + timer

For a user-level timer that survives reboots and catches missed runs (`Persistent=true`). Files are in [../examples/systemd/](../examples/systemd/).

```sh
mkdir -p ~/.config/systemd/user
cp ~/distillr/examples/systemd/distillr.service ~/.config/systemd/user/
cp ~/distillr/examples/systemd/distillr.timer   ~/.config/systemd/user/

systemctl --user daemon-reload
systemctl --user enable --now distillr.timer

systemctl --user list-timers distillr.timer   # confirm it's scheduled
journalctl --user -u distillr.service          # read the last run's output
```

Edit `WorkingDirectory` and `ExecStart` in the `.service` file to match where you cloned distillr.

## 3. Claude Code `/schedule`

If you run the Claude Code CLI, its `/schedule` skill registers a cron-scheduled agent that runs a command for you. From an interactive session:

```
/schedule
```

Describe the routine, e.g. *"Every day at 07:00, cd into ~/distillr and run `distillr run --deliver discord`."* Full walkthrough in [RUN_IN_CLAUDE_CODE.md](RUN_IN_CLAUDE_CODE.md#run-it-daily-from-claude-codes-scheduler).

## The "cron + webhook" pattern

The most common ask: fire once a day and drop the result into a Discord channel. distillr does the posting for you when you enable the `discord` channel. Set `DISTILLR_DISCORD_WEBHOOK_URL` and run:

```sh
distillr run --deliver discord
```

A minimal wrapper you can point cron at:

```sh
#!/usr/bin/env bash
set -euo pipefail
cd ~/distillr
export DISTILLR_DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/XXXX/YYYY"
distillr run --deliver discord
```

```cron
0 7 * * * ~/distillr/run-daily.sh >> ~/distillr/run.log 2>&1
```

### Raw pattern: cron + curl a webhook directly

If you want the underlying "post to a webhook on a timer" pattern without distillr's delivery layer (for example to pipe a one-line summary), a Discord webhook accepts a plain JSON `content` field:

```sh
#!/usr/bin/env bash
set -euo pipefail
WEBHOOK="https://discord.com/api/webhooks/XXXX/YYYY"

# Build today's digest to a file, then post a link/summary line.
cd ~/distillr
distillr run --deliver file
MSG="distillr: today's digest is ready in out/$(date +%F)/"

curl -sS -H "Content-Type: application/json" \
     -d "$(printf '{"content": "%s"}' "$MSG")" \
     "$WEBHOOK"
```

```cron
0 7 * * * ~/distillr/post-webhook.sh >> ~/distillr/run.log 2>&1
```

Prefer the built-in `--deliver discord` channel for the full formatted card + markdown; use the raw `curl` form only when you want to control the exact payload. See [DELIVERY.md](DELIVERY.md) for creating the webhook and why distillr posts for review rather than publishing.
