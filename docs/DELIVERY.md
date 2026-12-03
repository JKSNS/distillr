# Delivery

The three channels distillr can send a finished digest to (stdout, file, Discord), and why none of them publish anything for you.

Enable any combination with `DISTILLR_DELIVER` or `--deliver`:

```sh
distillr run --deliver stdout
distillr run --deliver file,discord
```

Every configured channel runs; a failure in one is reported but never loses the digest.

## Channels

### `stdout`

Prints the digest markdown to standard output. The default. Handy for piping, previewing, or capturing to a file yourself.

```sh
distillr run --deliver stdout
```

### `file`

Writes the markdown under `out_dir/<date>/<series>-<id>.md`. If `DISTILLR_RENDER_CARD=true` (needs the optional Pillow extra) a `.png` card is written alongside; if `DISTILLR_RENDER_VIDEO=true` (needs the `ffmpeg` binary) an `.mp4` is written too. Files are named by date and content id, so daily runs build a browsable archive without clobbering earlier ones.

```sh
distillr run --deliver file --out-dir out
distillr run --deliver file --card          # also render a PNG card
```

### `discord`

Posts to a Discord channel webhook. If a card was rendered it's attached as an image; otherwise the markdown goes as the message body (trimmed to Discord's limit, with a link to the full item). No bot, no gateway, no OAuth scopes; a webhook is all it needs.

```sh
distillr run --deliver discord
```

#### Create the webhook

1. In Discord, open the target channel and go to **Channel Settings** (the gear icon next to the channel name).
2. **Integrations -> Webhooks**.
3. **New Webhook** (name it, e.g. "distillr"; optionally set an avatar and the channel).
4. **Copy Webhook URL**.
5. Put it in your `.env`:

   ```sh
   DISTILLR_DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/XXXX/YYYY
   ```

   Or pass it per-run: `distillr run --deliver discord --discord-webhook-url https://discord.com/api/webhooks/XXXX/YYYY`.

If the URL isn't set, the `discord` channel reports `skipped` and the other channels still run.

## Operator-in-the-loop

distillr's delivery is deliberately **read-and-approve, not auto-publish**. It posts the day's digest to a place *you* read (a file on your disk, a channel you watch) and stops there. It doesn't tweet it, push it to a blog, email a list, or fan it out anywhere on your behalf. You stay the editor: read the card, and if it's good, you share it. This keeps a human between a machine-picked "paper of the day" and anything public.

That's why the built-in Discord surface is a single webhook post and nothing more: no approval bot, no auto-forwarding.

## A daily review setup

One setup that works well: run distillr daily and post the card to a **private Discord channel** you only use for review, a quiet feed of today's pick that you skim before anything goes further. Nothing gets published from there; the Discord post is where you review, not where you publish.

Point `DISTILLR_DISCORD_WEBHOOK_URL` at a private channel of your own, or use whatever review surface suits you:

- **File drop:** `--deliver file` into a synced folder or a static-site `content/` dir you review before building.
- **Email / Slack:** wrap `distillr preview` in a tiny script that pipes the markdown into your mailer or a Slack incoming webhook (same shape as the Discord one: a JSON body with the text).
- **stdout + your own glue:** `distillr preview` prints the markdown; do anything you like with it.

The example config for this setup is [../examples/config.daily-review.env](../examples/config.daily-review.env). Copy it and drop in your own webhook. To run it on a timer, see [SCHEDULING.md](SCHEDULING.md).
