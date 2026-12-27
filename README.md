# Hivewood

A cartoon studio for YouTube Shorts and TikTok. Scripts start from data: what goes viral on
YouTube, analysed against an explicit model of virality, then turned into original cartoons
and handed to [postpilot](../postpilot) for publishing.

The show: **Плітківці**, a Ukrainian village micro-sitcom (heroes and rules in
[docs/01-spec.md](docs/01-spec.md)).

Status: building, task by task ([docs/03-tasks.md](docs/03-tasks.md)). See
[docs/STATUS.md](docs/STATUS.md).

## Develop

The Claude runner comes from the private brain repo (package `brain`, ADR 003), fetched
over SSH here:

```sh
uv venv --python 3.12
GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url.git@github.com:.insteadOf \
  GIT_CONFIG_VALUE_0=https://github.com/ uv pip install -e ".[dev]"
uv run --no-sync pytest -q
uv run --no-sync hivewood --help
```

Keys go into `.env` (template: `.env.example`), never into git.

## Episodes

One folder per episode, `episodes/NNN-slug/episode.yaml` (ADR 001): `id`, `title`, `date`,
`source`, `scene`, `political`, `hook`, `loop`, `post` and `lines`. A line has `who` (a hero
key from `characters/cast.yaml`) and `ua`, plus optional `action` (a pose), `shot`,
`onscreen`, `sfx` and `pause` (seconds). Scenes are listed in `scenes/scenes.yaml`.

```sh
uv run --no-sync hivewood validate episodes/000-sample
```

## Voices

`hivewood voices <episode>` voices every line with HolosTTS on CPU (ADR 004) into
`work/<id>/voices/` (48 kHz mono wav per line, plus `voices.json`); unchanged lines come
from the cache. Bases and per-hero `fx` live in `characters/cast.yaml`. Recordings to clone
stay local in `recordings/` (gitignored): `volodymyr.wav`, later `wife.wav`. Until a
recording exists its heroes speak with a stand-in mix, marked `stand_in`, not for
publishing. Who agreed to what: `consent/`. Needs `ffmpeg` with rubberband.

```sh
uv pip install --index-url https://download.pytorch.org/whl/cpu torch
uv pip install -e ".[dev,voices]"   # same GIT_CONFIG_* as above
uv run --no-sync hivewood voices episodes/000-sample
```

## Timing and render

`hivewood timing <episode>` lays the lines out from the real wav lengths into
`out/<id>/timeline.json` (30 fps, 62-90 s). `hivewood render <episode>` turns it into
`out/<id>/video.mp4` with Remotion (ADR 005): 1080x1920, H.264 yuv420p, AAC 48 kHz, burned-in
Ukrainian captions. The clips are copied to `work/<id>/render/public/`; a render is skipped
when the timeline, audio and `animation/` sources are unchanged (`--force` renders anyway).
Needs Node 22. Sound effects (`sfx` in a line) are synthesized by `src/hivewood/sfx.py`;
the names allowed are in `sounds/sounds.yaml`. Scenes (`scene` in an episode) are listed in
`scenes/scenes.yaml` and drawn in `animation/src/scenes/`; the sheet of all of them with two
heroes: `(cd animation && npx remotion still SceneSheet ../docs/scenes/t13-sheet.png)`.

```sh
(cd animation && npm ci)
uv run --no-sync hivewood timing episodes/000-sample
uv run --no-sync hivewood render episodes/000-sample
uv run --no-sync hivewood check episodes/000-sample    # output contract, writes cover.png
HIVEWOOD_RENDER=1 uv run --no-sync pytest -q tests/test_render.py   # a real 2 s render
(cd animation && npm run dev)   # Remotion studio
```

## Telegram approvals

After creating the bot with [BotFather](https://t.me/BotFather), put its token and your
numeric Telegram user ID in `.env` as `TELEGRAM_BOT_TOKEN` and `TELEGRAM_OWNER_ID`. Never send
the token in chat. Send one local preview with `hivewood bot preview episodes/NNN-slug`; run
the poller and 15-minute clock with `hivewood bot run`.

For the user service, copy `deploy/hivewood.service` to
`~/.config/systemd/user/hivewood.service`, then run:

```sh
systemctl --user daemon-reload
systemctl --user enable --now hivewood.service
journalctl --user -u hivewood.service -f
```

Approval decisions are committed in `queue.yaml`. Rejection notes stay in ignored local
`work/queue-notes/`, because they may contain your own words. The autopilot button is hidden.

## Publishing through postpilot

`hivewood release episodes/NNN-slug --confirm` packages an episode approved in Telegram as a
postpilot contract v2 GitHub release (`reel/<id>`). It checks the MP4 and caption, uses the
first-frame cover, labels the media as AI-generated, and refuses an existing release tag. The
default release time is one hour ahead; override it with `--release-at` and an ISO 8601 offset.
The command requires `gh` CLI authentication. Only use `--confirm` after Volodymyr's OK for the
first public Hivewood release. Never put social credentials in Hivewood.

Each reel has two versions of one script ([ADR 010](docs/decisions/010-two-versions-of-a-reel.md)):
62-90 s for TikTok, Facebook and Instagram (`reel/<id>`) and 20-30 s for YouTube
(`reel/<id>-short`). `hivewood short <episode>` writes the short one as an episode of its own
under `work/`; the daily cycle builds both, shows them in one preview and releases both.
