# Hivewood

A cartoon studio for YouTube Shorts and TikTok. Scripts start from data: what goes viral on
YouTube, analysed against an explicit model of virality, then turned into original cartoons
and handed to [postpilot](../postpilot) for publishing.

The show: **Плітківці**, a Ukrainian village micro-sitcom (heroes and rules in
[docs/01-spec.md](docs/01-spec.md)).

Status: building, task by task ([docs/03-tasks.md](docs/03-tasks.md)). See
[docs/STATUS.md](docs/STATUS.md).

## Develop

```sh
uv venv --python 3.11
uv pip install -e ".[dev]"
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
