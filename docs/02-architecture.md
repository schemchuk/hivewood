# 02 — Architecture

How Hivewood works technically. Status: **approved v1 (2026-11-28)**. Source: `docs/01-spec.md`
(v1.1). Decisions: `docs/decisions/001-*.md` to `007-*.md`, all ACCEPTED; `008` and `009` (section 7)
ACCEPTED 2026-12-09.

Principle: learn from the beekeeper factory (`../beekeeper-ai-integrator`, ADRs 001-011),
which already turns a script into a published reel on Volodymyr's laptop for free. Hivewood
takes what proved itself there and adds what the factory does not have: monitoring, a daily
cadence and the virality checks. No code is shared by copy without a reason written in the ADR.

## 1. Overview

```
 YouTube Data API ──> monitor ──> research/*.yaml ──> ideas ──> script (episode.yaml)
   (free key)          (daily)      (in git)           (Claude headless, subscription)
                                                              │ checks: content rules C1-C6,
                                                              │ virality score (F7)
                                                              v
 Telegram bot  <── report, preview ── build: voices -> timing -> render -> check
 (approve / reject /                    (HolosTTS clones,  (Remotion,  (output
  autopilot buttons)                     Volodymyr + wife)   SVG heroes)  contract)
        │ approve or autopilot
        v
 GitHub release reel/<id> on schemchuk/hivewood ──> postpilot ──> YouTube Shorts, TikTok (public, through Buffer)
        │
 YouTube Analytics (own channel) ──> daily report, weekly note ──> next monitor round
```

## 2. Parts

| Part | What it does | Decision |
|---|---|---|
| Episode source | One `episodes/NNN-slug/episode.yaml` per episode: scene, heroes, lines (UA only), hook, loop, political flag, post text. Everything else is generated into `out/`. | ADR 001 |
| Pipeline | Python package, one CLI `hivewood`, steps `monitor`, `voices`, `timing`, `render`, `check`, `release`; each step skips unchanged work. CPU only, on the laptop. | ADR 002 |
| Brain | `claude -p` headless runs with versioned prompts, limited tools, JSON answers; validation loop up to 3 tries. Covers ideas, scripts, the virality score, the content checks. Within the cheapest subscription. | ADR 003 |
| Voices | HolosTTS (UA). Опанас from Volodymyr's recording, Одарка from his wife's; Степан, Гриць Якович, чорт and Гнідко from mixes of preset voices plus light fx (ADR 004, amended at T08), so no third person's voice is reproduced. Consent of both recorded in the repo. | ADR 004 |
| Picture | Remotion renders 1080x1920, 30 fps: heroes as SVG part sets (idle, talk, a few poses), a scene library for Плітківці, burned-in UA captions. Simple flat style. | ADR 005 |
| Monitoring and stats | YouTube Data API v3 with a free API key for the market scan (region UA, language uk, recent, sorted by views); YouTube Analytics API (read-only, own channel) for the daily report. | ADR 006 |
| Bot and runtime | One systemd user service on the laptop: Telegram long poller, 15-minute clock (including startup/wake catch-up), one serial worker for the long jobs, his taps handled at once by the poller. Owner-only buttons: approve or reject with a note; autopilot stays hidden. | ADR 007 |
| State | Queue decisions commit to `queue.yaml`; episode files and research snapshots stay in git. Free-text rejection notes, caches and the Telegram offset stay local. | ADR 007 |
| Publishing | GitHub releases `reel/<id>` (TikTok, Facebook, Instagram) and `reel/<id>-short` (YouTube, T100, ADR 010) with `manifest.json` (contract v2) in Hivewood's own public repo; postpilot project `hivewood`, approval `auto` (approval happens in Hivewood's bot), `max_per_day = 3`. | ADR 007 |

## 3. Daily cycle (one episode per day)

| When (Berlin) | Step |
|---|---|
| 06:00 | `monitor`: market scan + yesterday's own stats; snapshot to `research/` |
| 06:30 | Brain: 3 ideas from the snapshot and the queue; best one scripted, scored, checked |
| 07:00 | `build`: voices, timing, render, check |
| 08:00 | Telegram: daily report + preview of today's episode with buttons |
| until 17:00 | Volodymyr taps approve or reject (on autopilot: no tap needed) |
| 18:00 | Release to postpilot with `release_at` 18:00-19:00 (evening is prime time; to be tuned by data) |

Reject with a note: the brain reworks the script once and the build reruns; a second reject
drops the episode and today's slot stays empty. Times are a starting point, tuned later.

## 4. Costs

- Claude: the cheapest subscription; per day about 5 short headless runs (ideas, script,
  score, checks, report text). Checked against the plan's limits in the first week.
- YouTube Data API: free (10,000 units per day; a search costs 100, a video lookup 1). The
  daily scan uses about 1,500-2,500 units.
- TTS, rendering: local, free.
- Firecrawl: not used in the running studio (it was a research tool only).
- Budget left of 10 EUR per month: unused at the start.

## 5. What Volodymyr does once (asks before each)

1. Make `schemchuk/hivewood` on GitHub, **public** (postpilot reads public releases only).
2. A new YouTube channel for Hivewood, and a TikTok account (see the open question in 6).
3. A Google Cloud API key for the YouTube Data API, into `.env`.
4. A new Telegram bot via BotFather, token into `.env`.
5. Two voice recordings: his (he already has one for the factory) and his wife's, about
   1-2 minutes each of clean speech.
6. Reference pictures for the чорт and Гнідко.

## 6. Publishing to Hivewood's own channels (decided 2026-11-28: A)

**Hivewood's own YouTube channel through postpilot.** Postpilot publishes to one set of
"Volodymyr's accounts"; its channel `youtube` is the beekeeper one. Hivewood needs its own
channel (Ukrainian village sitcom and German IT automation in one channel would confuse the
algorithm and both audiences). Options:
- **A (recommended):** a request to postpilot, in its own process, to support a second YouTube
  channel and TikTok account (for example `youtube-hivewood`, `tiktok-hivewood`). Postpilot stays
  the one publisher of all his projects; Hivewood adds nothing Hivewood-specific to it.
- B: Hivewood uploads to YouTube itself. Faster, but a second publisher with its own tokens,
  against "never handle social tokens".
- C: publish to the existing beekeeper channel. Not recommended (above).

Also: the YouTube Analytics read-only token for the daily report. With A it could come from
postpilot's statistics later; until then Hivewood reads its own channel with a read-only
OAuth token in `.env` (ADR 006).

## 7. Drawn art and a walking rig (round 6, approved 2026-12-09)

Source: spec 5.8 (F21-F31), ADR 008 (the switch) and ADR 009 (rig and scenes).

```
 characters/style.yaml  (heroes: classic|drawn, scenes: classic|drawn)  read on every run
        │
        ├── classic: animation/src/heroes/*.svg, characters/rig.yaml, assets/scenes/*.png
        └── drawn:   art/drawn/heroes/*.svg, characters/rig.drawn.yaml,
                     art/drawn/scenes/<place>[-<time>]/layer-*.svg (+ still)
                     (reference only: art/reference/, rights ai_generated)
        v
 hivewood assets -> out/<id>/assets.yaml ──> assembly render (main path)
 rig.drawn.yaml -> rig.json ──────────────> hivewood render (fallback)   same walk, tested
```

- **Switch:** per run, per kind (heroes, scenes); `drawn` in the daily release only when all
  six heroes and eight locations are done and he says "так"; rollback is one line.
- **Rig:** human rig with `leg-front` / `leg-back` and knees; чорт adds `tail`, `trident`;
  Гнідко is a quadruped. Rig files list their own parts; assembly reads them from `assets.yaml`.
- **Scenes:** layered SVG per scene id; time of day is part of the id, so the script and the
  director only see more scene ids.
- **Tests:** per style; `rig.drawn.yaml` = `rig.json` = `assets.yaml` = SVG part ids; golden
  frames for the walk in assembly; a scene id missing in the active style fails `validate`.
- **Order of work:** the pilot (Опанас in the хата) first and his look; then Степан, Одарка,
  Гриць Якович, чорт, Гнідко, the other seven locations, the movements, the switch to
  `drawn` (tasks come at gate 4). The smooth-language criterion is its own task.
- **Cost:** none beyond today's; ElevenLabs only after assembly#15 and his key.
- **Touches other projects:** assembly (rig-driven parts, `walk`, golden frames; assembly#16),
  the director (only more scene ids and movements in its lists; director#27). Neither changes
  without its own gates.
