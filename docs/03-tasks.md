# 03 — Tasks

Small reviewable tasks with owner, acceptance criteria and tests.

Status: **approved v1 (2026-11-28)**; track E (T39-T50) approved 2026-12-09. T77-T81 (order T79, T77, T78, T80, T81) approved 2026-12-21. T82 (his word 2026-12-23). T83-T85 (his word and buttons 2026-12-23, producer session). Sources: `docs/01-spec.md`
(v1.1), `docs/02-architecture.md` (v1) and ADRs 001-007 (accepted 2026-11-28).

## How tasks are done

- One task per branch `feat/<id>-<slug>`, one PR per task, reviewable in about 10 minutes.
- Owner: Claude Code. A task is done when CI is green, docs are updated and the PR is merged.
- Claude Code reviews its own PR (`/code-review`) and merges it. Volodymyr's OK first only for
  tasks marked **OK**: anything that goes public, touches another repo or needs his ear or eye.
- Ports from the factory (`../beekeeper-ai-integrator`) are named in the PR, with the reason.
- Order: the production path first (a pilot episode made by hand), because accounts and keys
  are not ready yet; then monitoring, bot and publishing.

## Human tasks (Volodymyr only: accounts, secrets, recordings)

Claude Code gives the direct link and the steps one at a time; Volodymyr sends a screenshot.
Secrets go into `.env` only, by Volodymyr.

| ID | What | Unblocks |
|---|---|---|
| H1 | YouTube channel **Плітківці** (handle `@plitkivtsi` if free) as a brand channel under the same Google login as `shemchuk` (decided 2026-11-28: no new account; separate channel and stats). | T00, T17 |
| H2 | TikTok account **Плітківці**. | T00 |
| H3 | Google Cloud project with "YouTube Data API v3" enabled; API key into `.env` as `YOUTUBE_API_KEY`. | T05 |
| H4 | New Telegram bot via BotFather; `TELEGRAM_BOT_TOKEN` and his `TELEGRAM_OWNER_ID` into `.env`. | T16 |
| H5 | His wife's recording: 1-2 minutes of clean speech, in a quiet room, into a local folder (path given by Claude Code). His own recording exists in the factory. | T08 |
| H6 | Reference pictures for the чорт and Гнідко. Done 2026-11-29 as a description: чорт like Putin, Гнідко like Lavrov in massive glasses (spec 3.2). | T12 |
| H7 | Read-only YouTube Analytics OAuth token for the Плітківці channel (Claude Code guides when T18 is ready). | T18 |

## Tasks

### T00 — Request to postpilot: second YouTube channel and TikTok account · **OK**
- Depends on: H1, H2 (the channels exist).
- Change: an issue in `schemchuk/postpilot` (option A, architecture section 6): support more
  than one account per network, e.g. channels `youtube-hivewood`, `tiktok-hivewood`. Generic
  wording, nothing Hivewood-specific. Postpilot builds it in its own process.
- Accept: the issue is open and linked in `docs/STATUS.md`.

### T01 — Workspace scaffold
- Change: Python package `hivewood` (CLI `hivewood` with empty steps), ruff, pytest, GitHub
  Actions CI, `.env.example` with all key names (no values), `.gitignore` for `.env`, `out/`,
  recordings and caches.
- Accept: `hivewood --help` lists the steps; CI runs lint and tests on the PR.
- Tests: CLI smoke test.

### T02 — Episode format, cast and validator (ADR 001)
- Change: schema for `episodes/NNN-slug/episode.yaml` and `characters/cast.yaml` with the six
  heroes of spec 3.2 (key, name, voice settings, allowed poses); `scenes.yaml` listing the
  scenes that exist; `hivewood validate <episode>`.
- Accept: a hand-written sample episode validates; unknown hero, pose or scene, empty line,
  missing hook or loop each fail with a clear message.
- Tests: one test per rule.

### T03 — Virality model (F1)
- Change: `docs/virality-model.md` from `docs/research/001-viral-scan.md`: a checklist with
  weights (hook 1-2 s, loop, payoff, clear situation, hero recognisable, length) and the bar
  a script must pass.
- Accept: every checklist item cites the research; Volodymyr reads it (5 minutes).
- Tests: n/a (docs).

### T04 — Brain runner (ADR 003)
- Change: wrapper around the brain's shared `claude -p` runner (ADR 003, decision 6):
  prompt from `prompts/`, JSON output, timeout, limited tools, validation loop up to 3
  tries, an alert on the third failure.
- Accept: a fake `claude` in tests covers ok, bad JSON, timeout and three failures.
- Tests: unit tests with the fake.

### T05 — Monitor: market scan (ADR 006, F2, F3)
- Depends on: H3.
- Change: `hivewood monitor` runs the search set, keeps Shorts by length and writes
  `research/YYYY-MM-DD.yaml`; compares with earlier days to mark rising items; counts quota.
- Accept: one live run under 2,500 units; the snapshot is readable and committed.
- Tests: recorded API answers (no key in tests).

### T06 — Brain jobs: ideas, script, review, rework (F4-F7, C1-C6)
- Depends on: T02, T03, T04 (T05 for live ideas; a hand snapshot works before).
- Change: prompts `ideas`, `script`, `review`, `rework`; they load spec 3.2 (heroes, the
  engine of plain episodes, endings), the voice base and the virality model; `review` returns
  the score and each content rule as a JSON verdict.
- Accept: from one snapshot, 3 ideas each naming its source and heroes; one script that
  validates; review rejects a planted taboo line and a мат word in the first seconds.
- Tests: fixture runs with the fake; one live dry run noted in the PR.

### T06b — Flavour shares (brain rule his-words)
- Depends on: T06.
- Change: `characters/flavour.yaml` with the shares of flavoured lines (Опанас speaks for
  Volodymyr: mostly his words; the others mostly the folk library), checked after every
  script and rework like the factory's `flavour.yaml`; no `quoted` folk item verbatim.
- Accept: a script off the shares goes back to the brain with the counts.
- Tests: fixture episodes on and off the shares.

### T07 — Voices: synthesis (ADR 004)
- Change: `synthesize(text, voice) -> wav` on HolosTTS (port from the factory), per-hero
  settings and `fx` from `cast.yaml`, loudness normalised, 48 kHz; `hivewood voices <episode>`
  skips unchanged lines; `consent/` notes for Volodymyr and his wife.
- Accept: the sample episode is voiced; a second run synthesises nothing.
- Tests: interface and cache tests with a fake engine.

### T08 — Voice audition · **OK**
- Depends on: T07, H5.
- Change: one short line per hero, all six voices, in one audio file; settings tuned until
  Volodymyr picks.
- Accept: Volodymyr tells Опанас, Степан and Гриць Якович apart by ear and says "так" to all
  six. Settings committed in `cast.yaml`.

### T09 — Timing (ADR 001)
- Change: `hivewood timing` builds the timeline from real wav durations plus pauses; length
  check 10-30 s.
- Accept: the sample episode gets a timeline; a too-long episode fails with its length.
- Tests: unit tests.

### T10 — Remotion render skeleton (ADR 005)
- Change: Remotion project rendering 1080x1920, 30 fps from the timeline: one placeholder
  scene, placeholder heroes with the mouth switching while their line plays, burned-in UA
  captions in the Shorts safe area, audio mixed in.
- Accept: the sample episode renders locally to MP4; captions match the lines.
- Tests: render of a 2-second fixture in CI if it fits the time, else a local check script.

### T10b — Sound effects library
- Added 2026-11-29 (a small task before the next planned one, his OK).
- Change: synthesized effects (no samples, no licences) in `src/hivewood/sfx.py`, names in
  `sounds/sounds.yaml`; the validator and the writers know them; `timing` writes the wavs,
  the render plays them from the line's start.
- Accept: the sample's alarm is heard in the video. Animals wait for recorded CC0 samples.

### T11 — Hero designs: Опанас, Степан, Одарка, Гриць Якович · **OK**
- Change: SVG part sets (idle, talking, point, shrug, laugh) in one flat style; a sheet with
  all four side by side.
- Accept: Volodymyr says "так" to the sheet; heroes are recognisable at phone size.

### T12 — Hero designs: чорт and Гнідко · **OK**
- Depends on: H6.
- Change: as T11, from his description (H6, spec 3.2); satire of the figures, not of a people (C3).
- Accept: Volodymyr's "так" on the sheet.

### T13 — Scene library: Плітківці
- Change: scenes hut, fence, well, tavern, fair (plus the men's places from spec 3.2 if the
  ideas need them: river bank, garage); listed in `scenes.yaml`.
- Accept: each scene renders with two heroes in front; Volodymyr glances at a sheet.

### T14 — Check step (ADR 002)
- Change: `hivewood check` enforces the output contract: H.264 yuv420p, 1080x1920, 30 fps,
  AAC 48 kHz, 10-30 s, size within postpilot's limits, first frame usable as cover.
- Accept: a good file passes; each broken property fails by name.
- Tests: small generated fixtures.

### T15 — Pilot episode, by hand · **OK**
- Depends on: T06, T08, T09, T10, T11, T13, T14.
- Change: one full episode from script to MP4 with the real heroes and voices; nothing is
  published.
- Accept: Volodymyr watches it and says it would not make him blush. Lessons go into the
  virality model and the prompts.

### T16 — Telegram bot and service (ADR 007, F12)
- Depends on: H4.
- Change: systemd user service: poller, clock (every 15 min and on wake), one worker; only
  his user ID; preview with buttons approve, reject (asks for a note), autopilot (hidden).
- Accept: a preview reaches his phone; approve and reject with a note change the episode
  state in git; a stranger's message is ignored.
- Tests: handlers with a fake Telegram.

### T17 — Release to postpilot (ADR 007, F15, F16) · **OK**
- Depends on: T00 done in postpilot, T14.
- Change: `hivewood release` makes GitHub release `reel/<id>` with `manifest.json` (contract
  v2, `ai: true`), `video.mp4`, `cover.png`, `post_de.txt`; never twice for one id. A PR in
  postpilot adds project `hivewood` (`approval = "auto"`, `max_per_day = 2`).
- Accept: the first real release goes out only after his OK; postpilot accepts it.
- Tests: manifest and dedup tests.

### T17b — Ukrainian pair for Facebook and Instagram (hivewood #30) · **OK**
- Depends on: T17; postpilot ADR 028 and the ADR 027 amendment (FB/IG for hivewood).
- Change: every `reel/<id>` release also carries `video_ua.mp4` (same file as `video.mp4`)
  and `post_ua.txt` (same text as `post_de.txt`); the post must fit 8,800 bytes and 2,200
  characters with the label `Відео створено за допомогою ШІ / AI-generated video`.
- Accept: his "так" 2026-12-01; postpilot takes the pair on the next release.
- Tests: asset list and the Ukrainian caption limit.

### T18 — Own stats and daily report (ADR 006, F17)
- Depends on: H7, T16.
- Change: YouTube Analytics read-only; the 08:00 report in Telegram: yesterday's episodes,
  views, engaged views, average percentage viewed, subscribers, progress to 20M in 90 days,
  best and worst of the week.
- Accept: a report readable in 5 minutes; missing metrics are named, not guessed.
- Tests: recorded API answers.

### T19 — Daily cycle (architecture section 3)
- Depends on: T05, T06, T16, T17.
- Change: the clock runs monitor, ideas, script, build, preview and release at the set times;
  reject with a note triggers one rework; a second reject drops the slot.
- Accept: a full day runs on its own with one approve tap.

### T20 — Weekly note (F18)
- Change: Sunday note in Telegram with proposals on heroes, topics and length from the week's
  data; the virality model is updated by PR.
- Accept: the first note cites the numbers it relies on.

### T21 — Autopilot (F13, F14) · **OK**
- Depends on: 10-20 approved episodes.
- Change: the autopilot button appears; on autopilot every check still runs, a failed check
  stops that episode and tells him.
- Accept: Volodymyr switches it on himself.

### T23 — Numbers for the producer and the director (producer ADR 011) · **OK**
- Depends on: H7, T18. His "так" 2026-12-03 (the producer's training ground, its spec F9).
- Change: after the 08:00 report, `stats/<video_id>.json` for every released episode in the
  producer's contract `stats/v1`: ids, totals, the retention curve and the timeline of lines
  by id (`l<index>`), never their text. `hivewood stats` runs it by hand. Read-only, same
  token; `stats/` stays local (gitignored). No change to scripts, heroes, schedule or titles.
- Accept: the files of the released episodes pass the producer's `stats/v1` check.
- Tests: a recorded Analytics answer becomes a valid file; a video without enough views is
  written as "not enough data", not as zeros; no line text, no token in a file.

### T24 — Growth numbers in `stats/v1.1` (producer T20, ADR 013) · **OK**
- Depends on: T23. His "так" 2026-12-04 to the producer's track D (its T20: "exports in
  Hivewood and the factory add them, each as a small task there").
- Change: the export writes the producer's `stats/v1.1`: likes, comments, shares,
  subscribers gained in `totals`, views by traffic source (`insightTrafficSourceType`) in
  `traffic`. Same read-only token, one more Analytics query per video. No `packaging` yet:
  Hivewood keeps no title or cover version ids until its growth levers task.
- Accept: live files pass the producer's `stats/v1.1` check.
- Tests: a recorded answer becomes a valid v1.1 file; no counts or traffic from YouTube are
  left out, never written as zeros.

### T25 — Weekly note kept for the producer (producer T21, ADR 013) · **OK**
- Depends on: T20. His "так" 2026-12-04 (the producer's plan reads this note; it was only
  sent to Telegram, so the plan got none).
- Change: the Sunday note that goes to Telegram is also written to
  `stats/notes/<YYYY-Www>.md` (atomic write, same text). `stats/` stays local (gitignored).
  No change to the note's content, heroes, scripts or schedule.
- Accept: after a Sunday note, the producer's `his plan` shows it in Hivewood's reason input.
- Tests: one note per week is sent once and kept in its week's file; no temp file left.

### T26 — Growth levers in `growth.yaml` (producer T22, ADR 013) · **OK**
- Depends on: T19, T20. His "так" 2026-12-04 to the producer's track D (its T22: "release
  time, length range, virality weights and bar, topic and hero mix, title and cover rules
  move into `growth.yaml`, read by its code; defaults equal today's behaviour").
- Change: `growth.yaml` at the repo root, read on every run by `src/hivewood/growth.py`:
  release time (cycle), length range (timing, check), virality weights and bar (review and
  the model text the jobs see), hero lean (ideas), hashtag count (script check), and briefs
  to the writer jobs (topics; hook, structure, ending, loop, title, cover, description). A
  brief only sets an aim; lines, titles and posts stay the jobs' own (brain is law).
  `hivewood validate` names every value out of range. Virality weights and bar still change
  only with his "так" (virality model, section 5).
- Accept: with today's values the prompts, the model text and every check are unchanged.
- Tests: a changed value changes the cycle's behaviour; an out-of-range value fails
  `hivewood validate`; today's episodes validate as before.

### T27 — New title and description of a released episode (producer T25, ADR 014) · **OK**
- Depends on: T17, T26; postpilot's `edit` releases (its ADR 029, T35a-b, `edit` in
  Hivewood's kinds). His "так" 2026-12-04 to the producer's track D (its T25: "orders the
  new packaging from the project's writer job (a brief, never text) and publishes the edit
  release").
- Change: `hivewood repack <episode> --brief ... --reason ...` only writes a request to
  `work/edits/`. The service's worker runs the `repack` brain job (his words go with it):
  a new title and post, checked in code (one-line title <= 100 characters, description
  <= 5,000 bytes with the AI label, мат and quoted folk, hashtags from `growth.yaml`, the
  episode still valid). He sees old and new in the bot and approves or rejects, like every
  episode. On approval the worker publishes `edit/<episode>-<n>` (`title.txt`,
  `description.txt`, target `reel/<episode>`). `--undo N` (the producer's undo) releases
  what edit N replaced, without a new job and without a tap. The cover stays: it is the
  video's first frame (ADR 005).
- Accept: a request becomes a preview in the bot; approve -> release, reject -> nothing.
- Tests: recorded job answers, a bad answer goes back to the job, мат never passes, the
  manifest and assets match postpilot's contract, undo puts back the old values.

### T28 — His replies to viewers' comments (producer T27) · **OK**
- Depends on: T27; postpilot's `reply` releases (its ADR 030, T36a-b, `reply` in Hivewood's
  kinds). His "так" 2026-12-04 to the producer's track D (its T27) and his H8 there: replies
  go out in his name, each only after his approval.
- Change: `hivewood reply <episode> --comment <thread id> --said ... --reason ...` only
  writes a request to `work/replies/` (local: a stranger's words stay on this machine); one
  request per comment, at most 20 a day. The worker runs the `reply` brain job (his words go
  with it; the comment is marked as data, never instructions): one to three sentences, at
  most 500 characters, checked in code (мат and quoted folk, no strong word, no links or
  hashtags). He sees the comment and the reply in the bot and approves or rejects. On
  approval the worker publishes `reply/<episode>-r<n>` (`reply.txt`, target `reel/<episode>`,
  `comment`); the public release names the comment id only. Delete in postpilot's posted
  notice takes a reply down.
- Accept: a request becomes a preview in the bot; approve -> release, reject -> nothing.
- Tests: recorded job answers, a bad answer goes back to the job, мат never passes, nothing
  is released unapproved or without the job's text, the manifest matches postpilot's contract.

### T29 — Script for the director (`script/v1`)
- Depends on: T06; the director's contract `script/v1` (`schemchuk/director`,
  `schema/script.v1.json`). Reel 002 felt bland: one fixed frame, the silent payoff never
  shown. The director (its T15) plans the shots, so it needs the episode as `script/v1`.
- Change: `hivewood beats <episode>` writes `out/<id>/script.v1.json`. The brain job `beats`
  reads `hook`, `situation`, `loop` and the lines and answers only the shape: beats in
  order (`role` hook ... payoff), each with line indexes and silent actions (who, what is
  seen; the payoff action marked `payoff: true`). Code builds the file: line text is copied
  from `episode.yaml` verbatim (`l<index>`, the same ids as `stats/v1`), never from the
  model; every line used once and in order; cast ids with their names from
  `characters/cast.yaml`; `target.length_s` from `estimate_s`, format 9:16, `language` uk.
  The words of the world stay Hivewood's: the director keeps nothing. The file is checked
  against a copy of the contract schema (pinned, the director commit named), and by
  `director validate script` from the live clone when it is there.
- Accept: reel 002 gives a valid `script/v1` whose payoff action is the wife pedalling and
  the men switching to football, and every line is word for word the episode's.
- Tests: a recorded job answer becomes a valid file; a missing, repeated or reordered line,
  an unknown hero or no payoff action sends the answer back to the job (at most 2 rewrites);
  line text never comes from the answer.

### T29b — Voiced line lengths for the director (his "так" 2026-12-04)
- Depends on: T29, T09; director T15b (`script/v1.1`, rule `line-fits`).
- Change: when `out/<id>/timeline.json` matches the episode's lines word for word, `beats`
  writes `script/v1.1`: each line's `length_s` from its clip (end - start) and
  `target.length_s` the voiced reel's seconds; a stale or missing timeline leaves `script/v1`
  with the estimate.
- Accept: reel 002 directed again gives line shots at least as long as its voiced lines.
- Tests: the recorded 002 timeline gives the six lengths and 17.5 s; a stale one is ignored.

### T30 — How often the чорт, Гнідко and Гриць Якович appear (his word 2026-12-04) · **OK**
- His words: "появи чорта і коня ще не було в відео. нехай ці герої появляються в трьх із
  чотирьх серій. також появляються в половині дозволених разом"; "також Гриць якович має
  бути в чотирьох з шести серій". Spec 3.4 changed with them (was: political about 1 in 3-4).
- Change: `growth.yaml` levers `political` (`of_4: 3`, `together: 0.5`) and `regulars`
  (`hryts: {in: 4, of: 6}`); `hivewood.mix` counts the episodes made (the sample left out)
  and says what the next one needs: plain, one of the чорт and Гнідко, or both, and which
  regulars are in or out. The ideas job is told; ideas that differ go back. A script keeps
  its idea's cast of these heroes, a rework its episode's.
- Tests: every 4 in a row hold 3 political, half of those together; every 6 hold Гриць 4
  times; wrong ideas and scripts go back with the reason.

### T30b — Одарка in every episode, the core heroes may leave (his word 2026-12-04) · **OK**
- His words: "з кадру можуть зникати будь які з трох основних героїв, рідше два. мікс
  повинен бути завжди. лише Одарка незмінна, бо вона найбільше дружить з чортом".
- Change: `growth.yaml` `cast` (`always: [odarka]`, `core: [opanas, stepan, hryts]`,
  `two_out_of_4: 1`): Одарка in every episode; at least one core hero, two of them out at
  once in at most 1 of every 4. The fixed 2-3 heroes are gone from the ideas and script
  prompts (ideas may name up to 4); the mix decides the cast.
- Tests: Одарка missing or too few core heroes go back; 60 episodes in a row meet every lever.

### T30c — Never a crowded stage (his word 2026-12-04) · **OK**
- His words: "так число героїв на сцені повинно варюватися так, щоб не було тісно".
- Change: `growth.yaml` `cast.max_on_stage: 4` (the one-frame 2D stage fits 4); ideas with
  more go back; the ideas job is asked to vary the number. With the чорт, Гнідко and Одарка
  only one core hero fits, so such episodes do not count against `two_out_of_4`.
- Tests: 60 episodes in a row meet every lever with at most 4 heroes and varying numbers.

### T31 — The daily cycle stays up (his ask 2026-12-05) · **OK**
- His words: "розбери і виправ чому систематично зупиняється денний цикл".
- Found: four stops in four days, each for another reason (12-02 commit blocked by a hook,
  12-03 ideas `ClaudeError`, 12-04 old code under a new `growth.yaml`, 12-05 `build failed
  (OSError)`: a bare `uv sync` put torch 2.15 beside torchaudio 2.11, `_torchaudio.so` would
  not load). The alert gave only the stage, so each cause had to be dug out by hand.
- Change: torch and torchaudio pinned as a CPU pair from the PyTorch CPU index, and a default
  dependency group, so a bare `uv sync` gives a venv that voices; the cause and traceback of
  every stop go to the journal, and the alert says where to read them; the bot exits idle
  when its code changes and systemd starts the new code.
- Tests: the stop's cause is logged with its traceback; the code fingerprint; the service
  exits with code 3 after its code changes.

### Switch to assembly (assembly ADR 010) · his "так" 2026-12-05

The shared renderer `schemchuk/assembly` (in `~/VS_Code_projects/studio/team/assembly`)
renders a director's `shotplan/v1` with a project's assets. Hivewood switches to it in five
tasks, one per part of assembly's `docs/consumers.md`, each in its own window. Assembly never
writes to this repo. `hivewood render` (T10) stays as the fallback until a reel ships through
assembly without failures; the daily release never waits for assembly. Assembly's T11
(reel 002 through assembly) starts when T36 is done.

### T32 — Assembly on this machine (consumers part 1) · size S · **OK**
- Depends on: assembly T01-T10 (merged).
- Change: clone `schemchuk/assembly` to `~/.local/share/assembly`, run `assembly setup` once
  (ADR 008 of assembly: updates are `git pull`). `src/hivewood/assembly.py` finds the clone
  (`ASSEMBLY_HOME`, default `~/.local/share/assembly`) and runs its CLI through
  `uv run --project`; it pins the contract majors Hivewood speaks, `assets/v1` and
  `render/v1`, and refuses others by name. The director's clone stays where it is
  (`~/.local/share/director`).
- Accept: `assembly capabilities --json` prints the adapter (remotion-2d), its sizes,
  angles, moves, transitions and poses; `hivewood` reads them.
- Tests: a missing clone, a failing CLI and a wrong contract major each fail by name
  (fake CLI); CI does not need the clone.
- Done 2026-12-05: clone at assembly `6b114b9`, `setup` ok (remotion 4.0.547);
  `src/hivewood/assembly.py` reads the majors from the clone's `schema/<name>.v<N>.json`;
  `hivewood assembly` prints the adapter's lists (remotion-2d, 8 sizes, 5 angles, 10
  moves, 8 transitions, 5 poses).

### T33 — Scenes as images (consumers part 2) · size S
- Depends on: T13, T32.
- Have: seven scenes drawn in code (`animation/src/scenes/`, keys in `scenes/scenes.yaml`).
- Change: a Remotion Still `SceneStill` per scene id at 1080 x 1920, exported once by
  `hivewood scenes export` to `assets/scenes/<id>.png` (committed); one flat layer, no
  parallax for now. Rights in `scenes/scenes.yaml`: own drawing, CC0 or own licence,
  `commercial: true`, `ai_generated: true` (drawn by Claude). A test fails when a scene in
  the yaml has no image, or its drawing changed after the export (fingerprint).
- Accept: one PNG per scene id, he looks at the sheet of all seven and they match the
  scenes in today's videos.
- Done 2026-12-05: `src/hivewood/scenes.py`, `animation/src/SceneStill.tsx`; seven PNGs
  in `assets/scenes/` with `fingerprint`; sheet `docs/scenes/t33-sheet.png`. The writer's
  prompt gets only the scene keys, not the rights.

### T34 — Heroes for assembly (consumers part 3) · size S
- Depends on: T11, T12, T32.
- Have: six SVGs with the fixed part ids (`legs`, `arm-back`, `body`, `head` with
  `eyes-open`, `eyes-closed`, `mouth-closed`, `mouth-open`, `mouth-wide`, `arm-front`; our
  `hat` sits inside `head`), rig numbers in `animation/src/heroes/rig.ts`, poses in
  `pose.ts`. Line `action` already names a pose (`point`, `talking`, `shrug`, `laugh`).
- Change: `characters/rig.yaml` holds each hero's rig (`viewbox` [300, 400], `neck`,
  `front`, `back`, `blink`, `holds` for Гриць Якович's stick) and `poses` from what
  remotion-2d draws; `rig.ts` is built from it, so the two never part. Rights per hero
  (own drawing, `commercial: true`, `ai_generated: true`).
- Accept: `assembly check` names no hero problem for the six heroes.
- Tests: rig.yaml and the SVGs agree (every part id present); an action that remotion-2d
  cannot draw is refused by `hivewood validate`.
- Done 2026-12-05: `src/hivewood/heroes.py`, `hivewood heroes [--write] [--assembly]`;
  `rig.json` written from the yaml (a test fails when they part); `assembly check` ok for
  all six. SVGs go into assets.yaml as copies next to it (`heroes/<id>.svg`).

### T35 — `assets.yaml` per reel (consumers part 4) · size M
- Depends on: T07, T09, T10b, T33, T34.
- Have: voiced clips are WAV 16-bit PCM, 48 kHz mono (`work/<id>/voices/`); the timeline
  has each line's start and end; nine synthesized sounds (`sounds/sounds.yaml`).
- Change: `hivewood assets <episode>` writes `out/<id>/assets.yaml` (`assets/v1.2`,
  project `hivewood`, profile `9:16` 1080 x 1920 30 fps, captions `line`): the episode's
  heroes with their rig, the scene images, the sounds it uses (synthesized to
  `out/<id>/sounds/<id>.wav`, id spelled as assembly asks), and one `voice` entry per line
  (`l<index>`, the same ids as `script/v1`), its `who`, `text` verbatim, `audio` and `pose`
  from the line's `action`. Every asset carries `source`, `licence`, `commercial`,
  `ai_generated` (voices: clones with consent, `consent/`). Paths relative to the yaml,
  inside the repo (clips copied next to it, like render does).
- Accept: on reel 002, `assembly check <plan> out/002-20261201/assets.yaml` exits 0.
- Tests: the written file validates against a pinned copy of `schema/assets.v1.json`
  (assembly commit named); a line without a clip, a stale clip or an unknown pose fail by
  name.
- Sounds (assembly's answer 2026-12-05): the plan's `sound` is free text and an unknown one
  fails `assembly check`, naming the shot. The yaml is written after the plan, so each
  shot's sound text gets a `sounds` entry with id = assembly's `sound_id(text)` (lower case,
  each run of other characters -> `-`) pointing to the one of our nine that fits ("door
  creaks" -> creak); when none fits it is left out and the check fails loudly, and T36
  falls back. Tests: the mapping, and a sound with no match.
- Since director#22 (2026-12-05) T36 gives `direct` our nine with `--sounds`, so a plan's
  sounds are already our ids and the mapping is the identity; the nearest-sound mapping
  stays for a plan made without the list.
- Done 2026-12-05: `src/hivewood/assets.py`, `hivewood assets <episode> [--plan] [--check]`;
  the nearest-sound words in `sounds/match.yaml`; several sound ids may point to one
  synthesized file (`sounds/<our id>.wav`). Reel 002 with a real plan: `assembly check`
  exit 0.

### T36 — Render through assembly, own render as fallback (consumers part 5) · size M
- Depends on: T29, T29b, T32-T35; the director's `direct`.
- Change: the cycle's build step becomes: `hivewood beats` (script/v1.1) -> `director direct
  --avoid angle:overhead,pov --avoid move:crane,orbit --sounds <our nine>` (the ids of
  `sounds/sounds.yaml`, read from the file, not typed in code; director#22) -> `hivewood assets` ->
  `assembly render <plan> <assets> -o out/<id>/video.mp4 --wait 600 --json`. Exit 0: the
  video and `video.mp4.render.json` are kept, then `hivewood check` as today. Any failure on
  that path (beats, director, assets, assembly; its record names the stage, shot and
  reason) is logged, told to him in the preview message, and `hivewood render` makes the
  video instead, so preview and release go on. `growth.yaml` lever `render: assembly |
  own` (default `assembly`) switches it off without code.
- Accept: reel 002 renders through assembly, passes all 11 `hivewood check` properties and
  `assembly record out/002-20261201/video.mp4 --json` validates; he watches it. Then the next
  daily reel goes out rendered by assembly. After one reel released without fallback, T10
  stays only as the fallback (its removal is a later task with his word).
- Tests: a fake assembly exiting 0 keeps its video; non-zero, timeout and a busy lock each
  fall back to `hivewood render` and say so; the lever `own` skips assembly; the director is called with `--sounds` naming exactly the ids of `sounds/sounds.yaml`.
- Code done 2026-12-05: `src/hivewood/build.py` (`make`), used by the cycle's build step and
  by `hivewood build <episode> [--renderer assembly|own]`; the plan is `out/<id>/shotplan.json`,
  a fallback's reason is `out/<id>/render.fallback.txt` (taken from assembly's record) and
  heads the preview's caption. Reel 002 live: beats, director and assets pass; assembly
  refuses at timing (voice 20.27 s against the plan's 17.5 s): the director's line shots are
  shorter than their lines (`line_fits` allows -10%, no tail), filed as director#24. Our
  render stepped in as designed. Accept waited for director#24.
- 2026-12-05 after director#25: reel 002 rendered by assembly, no fallback (17.6 s, 0.78
  min wall); all 11 `hivewood check` properties pass; `assembly record --json` exit 0, no
  failures. Seen on a sheet: close-ups crop the heads of the heroes behind, and captions
  sit mid-frame over the speaker, not in our upper band. He named both; fixed in
  assembly#11 (PR #12, `a4f0a2a`: captions in the upper safe band, no head cut). Rebuilt
  15:47: by assembly, 11/11, captions on top, heads whole. He watched it: "ок" (15:50).
  Left: the next daily reel goes out by assembly; then T10 stays only as fallback.

### T37 — Facebook reel copied to his send folder (hivewood #57, his ask 2026-12-05) · size S
- Change: right after a fresh release (cycle and `hivewood release`), `video_ua.mp4` (the
  Facebook/Instagram video) is copied as `<id> <title> - Facebook, Instagram.mp4` into the
  folder named by `HIVEWOOD_SEND_DIR` (environment or `.env`, a machine setting; unset = no
  copy). His word: only the Facebook reels, not the YouTube/TikTok ones. A failed copy is
  logged and never stops the release. Reels 002-005 are there by hand; starts from 006.
- Tests: the copy lands with that name and nothing else; `.env` is read; unset does nothing;
  a failed copy logs and returns.

### T38 — Render temp folders removed after each run (hivewood #59, cycle stop 2026-12-06) · size S
- Change: our Remotion render and every `assembly` call run with their own `TMPDIR`
  (`hivewood.scratch.private_tmp`), removed afterwards whatever the end. Remotion left a 45 MB
  bundle in /tmp per render; 159 of them filled the 7.5 GB tmpfs and both render paths of 007
  failed with ENOSPC.
- Tests: the render child gets a private TMPDIR and it is gone after success and failure.

## Track E: drawn art and a walking rig (his "так" to round 6, spec 5.8 and ADR 008-009, 2026-12-09)

Sources: spec F21-F31, architecture 7, ADR 008 (switch) and 009 (rig, scenes). His sheets and
pictures are in `~/Desktop/тимчасова` (temporary: T39 copies them into the repo). The daily
release never waits for this track and never breaks because of it: until T49, drawn art
appears only in pilot builds (`hivewood build --style drawn`). Heroes and scenes are redrawn as
SVG over his sheets and pictures; voice, words, world and heroes stay as the brain and the
earlier rounds set them. Assembly's side (rig-driven parts, `walk`, golden frames) is its own
tasks A-T12 and A-T13 (assembly#16, its own gates), named here only as dependencies.

### T39 — Art spec, reference sheets and the switch · size M · **OK**
- Depends on: none.
- Change: `docs/art/drawn-style.md` (canvas 300 x 400, part ids, joint points `hip` `knee`
  `neck`, line weight, palette, how a layered 9:16 scene is cut; the time-of-day names);
  his six sheets and 20 pictures copied to `art/reference/` with `rights.yaml` (`ai_generated:
  true`, source: his sketches); `characters/style.yaml` (`heroes`, `scenes`: `classic |
  drawn`, default `classic`) read on every run by `hivewood assets`, the own render and
  `validate`; `hivewood build --style drawn` for pilot builds (ADR 008).
- Accept: with no `style.yaml` or `classic`, today's episode builds byte-for-byte as before;
  `--style drawn` with no drawn art fails by name; he reads the style page and says ok.
- Tests: the switch reads each value and a missing file; `classic` output unchanged
  (fingerprint of an existing episode); rights file covers every reference file.

### T40 — Pilot rig: Опанас · size M
- Depends on: T39.
- Change: `art/drawn/heroes/opanas.svg` with parts `leg-front`, `leg-back` (each `hip`,
  `knee`), `arm-back`, `body`, `head` (eyes, mouth, hat inside), `arm-front`;
  `characters/rig.drawn.yaml` (viewbox, points, `moves: [idle, talking, point, shrug,
  laugh]` first); `rig.json` written from it (`hivewood heroes --style drawn --write`).
- Accept: a sheet of Опанас in every old pose, drawn in the new style, matches his sheet;
  he looks at it.
- Tests: every part id in the SVG; rig.drawn.yaml = rig.json; a missing point fails by name.

### T41 — Walk cycle in the rig · size M · **done** (PR #71)
- Depends on: T40.
- Change: `walk` in `rig.drawn.yaml` (4 phases, legs and arms in opposite phase, a small sway
  of `body`) and in the own render (`animation/src/heroes/pose.ts`, mirroring assembly's
  T12); a Still sheet of the 4 phases.
- Accept: a short clip of Опанас walking in place and across the frame; he looks at it.
- Tests: the 4 phases are distinct and loop (first = fifth); a hero without `leg-*` parts
  refused for `walk` by name.

### T42 — Location хата, 9:16 layers, four times of day · size M · **done** (PR #72)
- Depends on: T39.
- Change: `art/drawn/scenes/hata-{dawn,morning,golden-evening,starry-night}/layer-*.svg`
  (sky / hut / trees and fence / road) and a flattened still each; ids in
  `scenes/scenes.yaml` for the drawn style, with rights; the writer's list of scene ids comes
  from the active style.
- Accept: the four хата pictures look like his, in layers; each renders at 1080 x 1920.
- Tests: each id has its layers and still; a scene id missing in the active style fails
  `validate` by name; the layers fingerprint like T33.

### T43 — Pilot reel: Опанас у хаті · size M · **OK**
- Depends on: T40, T41, T42, T39; for the main path assembly T12-T15 and our T51 (assembly#31, approved). The own render alone can show the pilot earlier: build it first with `--renderer own`, then through assembly when T12-T15 are in.
- Change: a pilot episode (entry, walk, a gesture, a line, exit) built with `--style drawn`
  through assembly, and by the own render as the fallback; the same walk in both, compared
  by golden frames.
- Accept: **his look** at the pilot: does the movement style suit him. Nothing else of
  track E starts before his word.
- Tests: assembly and own render agree on the walk (golden frames); a daily build with
  `classic` is untouched.
- Second half run 2026-12-10 (assembly `5401aba` = T12-T15, director `a4737af` = T17, our T51 and
  T52): `hivewood build pilot/900-opanas-u-khati --style drawn --renderer assembly` goes through
  beats, director (`--avoid` from capabilities, `--moves walk`), assets and `assembly render`
  with no failure; clip `art/drawn/sheets/pilot-opanas-u-khati-assembly.mp4` (14.2 s, 1080 x 1920,
  record `render/v1.1`, status ok). **Not done, and not worked around:** the walk does not cross
  the frame (no entry, no exit): assembly T14 wants `from`/`to` on an `acts` entry, and nothing
  upstream says them: the director's `moves` entry is `{who, move}` only (shotplan/v1.1) and the
  episode's actions have no walk, so our `acts` cannot carry them without inventing. Needs: a
  direction in the plan (director) or in the episode (ours), then T51 fills `from`/`to`. The golden-
  frame comparison with the own render waits for it too: assembly's camera frames the plan's
  shot sizes (the plan chose medium_close and close, the legs are not in frame) and the own
  render shows the whole stage, so the two do not yet show the same walk.

### T44 — The other walkers: Степан, Одарка, Гриць Якович · size M · **done, accepted by him 2026-12-11**
- Built 2026-12-10 (`feat/T44-walkers`, his word: draw them in every view for walking): `tools/drawn_humans.py`
  writes `art/drawn/heroes/<id>.svg`, `<id>-side.svg`, `<id>-back.svg` for the three (own skeleton
  and costume each, over his turnarounds), `characters/rig.drawn.yaml` has them with views, a walk
  per view and `holds: true` for Гриць Якович (his stick is part of `arm-back`, also in the views);
  the own render knows their art. Sheets: `art/drawn/sheets/<id>-views.png` (the three views) and
  `<id>.png` (the five poses). Tests: `tests/test_drawn_walkers.py` (parts and faces per view,
  head and hips agree between views, scale band, `holds`, assets with views, a missing view walk
  fails by name). The heroes of one episode agree in scale: one canvas, feet on y = 398, Гриць
  the lowest.
- Depends on: T43 (his ok).
- Change: three SVGs and their rig entries (Гриць Якович holds a stick: `holds`), each with
  the whole movement set that exists; a sheet per hero.
- Accept: he looks at the three sheets.
- Tests: as T40 for each; the heroes of one episode agree in scale.

### T45 — чорт: tail, horns, trident · size M · **done, accepted by him 2026-12-11**
- Built 2026-12-10 (`feat/T45-T46-chort-hnidko`, with T46): `tools/drawn_creatures.py` draws `chort`,
  `chort-side`, `chort-back` (suit version; horns inside `head`; `tail` with its pivot in `points`;
  `trident` its own part, planted, held in the back hand: `holds: true`), rig entry with a walk per
  view; the own render swings the tail with the step. Sheet `art/drawn/sheets/chort-views.png`.
  Not yet: the tail's own animation while he stands (assembly T17); the trident does not
  travel with the walk, it stands planted.
- Depends on: T44.
- Change: `chort.svg` with `tail` (own animation, independent of the walk), `trident` (held),
  horns inside `head`; rig entry; his sheet is the basis.
- Accept: he looks at the sheet and a walk clip with the tail swaying.
- Tests: part ids; the tail animates while the walk stands still and while it runs.

### T46 — Гнідко: a four-legged rig · size L · **done, accepted by him 2026-12-11**
- Built 2026-12-10 (same branch): `kind: quadruped` in the rig file (parts `tail`, `leg-front-b`,
  `leg-back-b`, `body`, `leg-front-a`, `leg-back-a`, `mane`, `head`; walk fields the four legs, `head`
  bob, `lift`, `sway`), diagonal gait, front / side / back art (glasses, embroidered white shirt, red
  sash, red spiky tail), own render turns every leg round its hip. No `muzzle` part: the muzzle
  is part of `head`. `assembly check` accepts the assets; assembly's own quadruped rig (its T18) is
  what draws him there. Sheet `art/drawn/sheets/hnidko-views.png`. Tests `tests/test_drawn_creatures.py`.
- Depends on: T44, assembly T18 (quadruped rig) and T17 (held / own-animation parts).
- Change: `hnidko.svg` with `leg-front-a/b`, `leg-back-a/b` (knees), `mane`, `tail`, `head`
  with `muzzle`; a horse's 4-beat walk; rig entry.
- Accept: he looks at a clip of Гнідко walking beside a walker.
- Tests: part ids; the 4 beats are distinct and loop; assembly draws the same.

### T47 — The other seven locations · size L · **done, accepted by him 2026-12-11**
- Built 2026-12-11 (`feat/T47-locations`, his word: make the locations): `tools/drawn_locations.py`
  (Pillow, run with `python3`) makes the sixteen new ids from his own pictures instead of
  redrawing them: the picture is scaled to the canvas, cropped around its centre of interest, set
  in the middle of 1080 x 1920 and carried on above and below from its own edges. One layer each
  (`layer-1-back.svg`, the picture inside) and a `still.png`; the хата was replaced the same way on 2026-12-11 (his word), its hand-drawn four layers removed.
  `scenes/scenes.drawn.yaml` lists twenty ids, the own render knows them. Sheet
  `art/drawn/sheets/locations.png`. Not done: no parallax in the new ones (one layer; splitting
  his picture into sky / middle / ground needs a cut by hand or a segmentation pass), the
  carried-on sky and ground are plain washes, and 
- Depends on: T42.
- Change: річка, колодязь-журавель, тин (each in four times of day), корчма, гараж
  винахідників, кузня, ярмарок (one picture each), in layers like T42; ids and rights in
  `scenes/scenes.yaml`. May be split by place when a PR passes about 10 minutes of review.
- Accept: a sheet of all eight locations (all times of day); he looks at it.
- Tests: as T42 for every id; the count of ids is 4 x 4 + 4 = 20.

### T48 — Extended movements · size M · **done, accepted by him 2026-12-11**
- Built 2026-12-11 (`feat/T48-movements`): `cycles` in `characters/rig.drawn.yaml` (one looped cycle
  of a few phases per movement, any of leg-front, leg-back, arm-front, arm-back, head, lift, sway,
  same fields in every phase), checked in `heroes.py` (`_cycles`) and written to `rig.drawn.json`,
  and into `moves` of `assets/v1.5` through `drawn_spec`. All five humans do `wave`, `sit`,
  `carry`, `look_around`, `hands_on_hips`, `head_shake`; Гриць Якович and чорт hold a prop in the
  back hand, so their `carry` and `hands_on_hips` use one arm and `arm-back` is refused by name;
  Гнідко does `walk`, `idle`, `head_shake` (any other is refused: "a quadruped cannot wave").
  Own render: `animation/src/heroes/moves.ts`, sheet `art/drawn/sheets/opanas-moves.png` (six rows,
  four moments) and clip `opanas-moves.mp4` (`MoveSheet`, `MoveClip`). `hivewood heroes --style
  drawn --assembly` now checks every movement of every hero (assets/v1.5, one act each).
  Reworked on his word 2026-12-11 (`feat/T48-sit-and-turn`): the legs of the five humans are cut at
  the knee (`knees: true`, parts `shin-back` / `shin-front`, `tools/drawn_knees.py`), a shin follows
  its leg and bends about the knee point (`parent` in the assets points), so `sit` has bent knees;
  a head turn is a phase field `turn` (-1..1: the head narrows and shifts, eyes and mouth go
  further, a small tilt besides) for `look_around` and `head_shake`; the ground shadow is its own
  group `shadow` in every drawn SVG and stays on the ground. Assembly T16 (schemchuk/assembly#38)
  draws the same from the same data; `hivewood heroes --style drawn --assembly` passes for every
  movement of every hero (run it against a checkout of assembly at `95903b6` or later; the live
  clone `~/.local/share/assembly` must be pulled first).
  Weak spots, honest: the nose and brows do not shift with the eyes; чорт's face is a picture, so
  his turn only narrows it; `carry` holds the arms against the belly, no prop; the cut shows a
  raw edge at the bent knee; the side and back views walk only.

### T49 — Switch the release to the new style · size S · **done, accepted 2026-12-11 (his "приймай")**
- Depends on: T43-T48, T51, T52, assembly T12-T18 (assembly#31, approved), director T17 (director#28, approved).
- Change: `characters/style.yaml` `heroes: drawn`, `scenes: drawn` after his "так" that
  everything is ready for a full release; the next daily reel goes out in the drawn style;
  the classic files stay (their removal is a later task with his word).
- Accept: one reel released in the new style without a fallback; rollback tried once on a
  test build (one line back to `classic`).
- Tests: both styles pass `hivewood check`; a daily cycle in each style builds.
- Built 2026-12-11 (`feat/T49-switch-release`, his word: "бери т49" after accepting T43-T48):
  `characters/style.yaml` is `heroes: drawn`, `scenes: drawn`; the classic files stay. Rollback is
  one word in that file, or `hivewood build --style classic` for a one-off. `tests/conftest.py`
  runs every test on classic unless it is marked `shipped_style` (the shipped file is drawn, the
  sample episode and the tests' partial copies are classic); the shipped switch has its own test.
  Note: released episodes with classic scene ids (`fence`, `hut`) no longer validate under drawn,
  a new episode takes the drawn ids from the writer's list.
- Accepted 2026-12-11 by his word ("щодо релізу. він мені сподобався, приймай") on the released
  013. Note: that reel came from our own render (Claude was logged out at 16:04, `beats` failed,
  `render.fallback.txt`), so the assembly path's first daily reel is still to come; his word
  closes the task. What he saw there (every hero marching in and out together) is T58.

### T50 — Smoother script language (F30) · size M · **done** (PR #67, his word 2026-12-09 "бери т50", closed by him 2026-12-09)
- Depends on: none (independent of the art).
- Change: a `flow` criterion in the script-scoring job's rubric (versioned prompt, brain's
  voice stays law), tuned on episodes 001-010; a brief for the writer in `growth.yaml`
  (the producer's lever, `knowledge/his/levers.yaml` there); lines read as connected speech,
  not a string of quotes.
- Accept: on episodes 001-010 the criterion separates the choppiest from the smoothest, he
  reads three before and after and says ok.
- Tests: the rubric is versioned and the job returns the criterion; the criterion never
  changes a hero's words (a script's lines are compared before and after the check).

Sound for the new movements (steps, hooves, tail) is not a task here: it waits for assembly#15
and his ElevenLabs key.

### T51 — The drawn style in `assets.yaml` · size M · **done**
- Depends on: T40, T42; assembly T12 (the `assets/v1.5` schema). His "так" on assembly cycle 3 (assembly#31) given 2026-12-10.
- Change: `hivewood assets` writes, for the active style, each hero's `parts`, `points` and
  `moves` (from `rig.drawn.yaml`) and each scene's `layers` and `still` (from
  `art/drawn/scenes/`) into `out/<id>/assets.yaml`; a walk across the frame (`from`, `to`,
  start, length) from the episode's actions; rights as today. `classic` writes what it writes now.
- Accept: `assembly check` passes on a pilot's `assets.yaml`; a classic `assets.yaml` is
  byte-identical to before.
- Tests: each field comes from the rig and scene files (change one, the output follows);
  `classic` fingerprint unchanged; a hero listing a movement the rig lacks fails by name.
- Done 2026-12-10 (`tests/test_assets_drawn.py`, assembly `7632139`): the drawn file is
  `assets/v1.5` (classic stays `assets/v1.2`, sha256 pinned from before). A hero's `parts`, `rig.points`
  (a leg's `pivot` is its hip, plus `knee`) and `moves.walk` come from `rig.drawn.yaml`; a scene's
  `image` (the still) and `layers` (far to near, equal depth steps) from `art/drawn/scenes/<id>/`,
  rights from `scenes.drawn.yaml`; `acts` come from the plan's shot `moves` (`{who, move}`, whole
  shot). A `moves` entry with no cycle in the rig fails by name; so does a plan movement the hero
  lacks. `assembly check` passes on a pilot file (the plan there without `moves`: assembly's
  `shotplan` schema has no `moves` until director T17 lands). **Not here:** the walk's `from` /
  `to`, start and length: the v1.5 `act` has no such fields, they come with assembly T14; then
  this task's `acts` get them from the plan's shot.

### T52 — What the director is told · size S · **done**
- Depends on: T51; director T17 (director#28, approved) and assembly T13 (capabilities).
- Change: the build reads `assembly capabilities --json` to make `--avoid` (today a fixed
  list in `build.py`) and passes `--moves` (the active style's movement ids from the rig
  file) and `--sounds` to `director`; so a new capability of assembly or a new movement of a
  hero reaches the director with no code change here.
- Accept: with `drawn`, the plan for the pilot script may use `walk` and every `moves` entry
  is from our list; with `classic`, the director's command line is what it is today.
- Tests: the command line for each style; a capability dropped from assembly's list lands in
  `--avoid`.
- Done 2026-12-10 (`tests/test_build.py`): `--avoid` is the director's shot vocabulary (its
  `schema/shotplan.v1.json`, per field size/angle/move/transition) minus what `assembly
  capabilities --json` lists; with today's assembly that is the old `angle:overhead,pov` and
  `move:crane,orbit`, so the `classic` command line is unchanged. `--moves` (drawn only) is the
  moves of the drawn rig that assembly lists in `movements` (today: `walk`); if assembly has no
  `movements` (older than its T13) or none of them is in the rig, the build fails at stage
  `assembly` by name before the director is asked. Assembly is now opened before the director.
  `--sounds` as before. The live clones in `~/.local/share/{assembly,director}` must be on
  assembly T13 and director T17 for `drawn`.

### T53 — Views of a hero: Опанас from the side and from behind · size M · **done, accepted by him**
- Why: the pilot crossed the frame with the front art only, so Опанас slid sideways like a crab.
  His word: heroes walk forward, back, left and right. Depends on assembly T20 (`facing`, `views`,
  merged `392df42`) and director T19 (`from`/`to`, merged).
- Change: `art/drawn/heroes/opanas-side.svg` (looks right; assembly mirrors it to walk left) and
  `opanas-back.svg`, redrawn over his turnaround (side profile, rear); same part ids and joints;
  `characters/rig.drawn.yaml` gets `views: {side, back}` per hero (own svg, joints, `walk`);
  `drawn_spec` writes `facing: front` and `views` into `assets/v1.5`; `rig.drawn.json` carries
  them for the own render; each view is checked like the hero (a missing walk, an unknown
  field, a missing body part fail by name). Sheet `art/drawn/sheets/opanas-views.png`.
- Accept: **his look** at the sheet. Tests: the rig, the json, `assets/v1.5` against assembly's
  schema; the classic rig untouched.
- T44-T46: every new hero comes with its side and back views (the rig file requires `views`
  for a hero that walks across a frame: T54 refuses a crossing without them).

### T54 — The walk has a direction, in both renders · size M · **done**
- Done 2026-12-10 (`feat/T54-walk-direction`; assembly `392df42`, director `9b7f3cb`): `plan_acts` carries the
  plan's `from`/`to` into `acts`; the own render draws the side view while a hero walks in and out
  (`DrawnStage.tsx`, `WalkClip.tsx`, `walkOfView`), the front art standing. The pilot was built
  again by both renders: the director now writes `moves` with `from`/`to` (`shotplan/v1.2`, a
  `full` shot) and assembly draws the side view crossing left to right; frames in
  `art/drawn/sheets/pilot-walk-compare.png` (assembly left, own right), clips replaced. Test:
  both renders read the same walk numbers (assets.yaml = rig.drawn.json). **Not equal and
  noted:** the two renders do not give pixel-equal frames (assembly frames the plan's shot size
  and parallax, the own render the whole stage); the walk phases are the same numbers. The
  director's plan also has a one-second last shot `left` to `center` (a walk-in where an exit
  was meant): the director's craft, not worked around here.
- Depends on: T53, director T19, assembly T20.
- Change: the plan's `moves` entry `from`/`to` go to the assets `acts` (assembly T14); the
  own render draws the same views (side mirrored when it goes left, back going away, front
  coming near) with the same eased crossing; the pilot is built again through assembly and
  by the own render; the golden-frame comparison of the two renders on the walk.
- Accept: the pilot's Опанас walks in from `left`, stops, speaks, walks out to `right`, never
  sideways with his face to the viewer; the two renders agree in golden frames.

### T55 — What assembly T18 asks of us: walks in the assets, held and own-animation parts · size M · **done, accepted 2026-12-11 (his "ок")**
- Source: assembly T18 (PR #40, `349a0e2`, 2026-12-11), its acceptance on episode 013-20261211
  (read only). Assembly draws the quadruped from our rig data and passes `assembly check`; what it
  found is on our side.
- Depends on: T51, T52, T54 (done); assembly T14, T17, T18 (done), director `moves` with `from`/`to`.
- Change:
  1. **Walks in the shipped episode.** Episode 013's `assets.yaml` has no `acts` and its plan no
     `moves`, so nobody walks in the assembly render (the own render walks everyone in and out).
     Make the daily build write `acts` for the heroes that enter and leave (Гнідко included), from
     the director's `moves` with `from`/`to` (T54), and make sure the director is asked for them.
  2. **Held and own-animation parts.** Write `rig.points[part].parent` (the trident follows the
     hand) and `rig.points[part].own` with a looped movement (the tail of чорт and Гнідко swishes
     while they stand) into `assets.yaml`; the own render draws the same.
  3. **Optional, art decision for him:** Гнідко walks in diagonal pairs (four phases, two leg
     patterns). A true four-beat walk is one set of numbers per leg in `rig.drawn.yaml`; ask him
     before changing the gait.
  4. **Classic daily path.** `characters/style.yaml` is drawn since T49, so the classic path is not
     a daily build any more; keep one test build with `--style classic` through assembly.
- Done 2026-12-11 (`feat/T55-acts-parents`; assembly `349a0e2`, director `9b7f3cb`): (1) the drawn
  script's `context` asks the director for a walk in and a walk out for every hero, Гнідко too
  (`beats.STAGING`); `acts` come from its `moves` with `from`/`to` (`plan_acts`, T54); a hero the plan
  never walks is logged (`assets.standing_heroes`). Episode 013 built again through assembly, no
  `render.fallback.txt`: six `acts`, all four heroes walk. (2) `characters/rig.drawn.yaml` `points`
  take `parent` and `own`: чорт's `trident` follows `arm-back` (the back hand), both tails have
  `own: swish`, a looped `cycles.swish` that no `moves` list names (the director is never offered
  it), every view the same; `assets.yaml` writes them, `rig.drawn.json` carries `links` and the cycle,
  `DrawnStage.tsx` draws the same numbers (the old invented tail sway is gone). (3) Гнідко's four-beat gait: his "так" (Telegram, 2026-12-11 12:49), built in `feat/T55-hnidko-gait`. (4) `--style classic`
  test build of episode 004 through assembly passes `hivewood check`. Tests: `tests/test_drawn_parts.py`.
- Accept: a rebuilt 013 through assembly with no fallback, where Гнідко and the others walk in and
  out; the trident stays in the hand and the tails swish standing; his look at the clip.
- Tests: `assets.yaml` of a built episode has `acts` for every entering hero; `parent` and `own`
  are in the assets and `assembly check` passes; a `--style classic` build passes `hivewood check`.

### T72 — A кум always names his кум; the чорт is nobody's (his word 2026-12-18) · size S
- **Why:** "в одній із серій одарка назвала чорта кумом. ... чорт нікому не кум. я не хочу
  більше щоб таке повторилося." In 019 Одарка says "А мир же, куме!" with the чорт beside her;
  T63's check let it pass, it looked only at who speaks.
- **Change:** `writers.kin_problems`: a кум's "куме" / "кумо" / "кумонько" names the one it is
  said to in the same line: Опанас and Одарка "куме Степане" only, Степан "куме Опанасе" or
  "кумо Одарко"; a bare call, a "кумо" from Опанас or Одарка, a wrong name are sent back to the
  writer with the words to use. Prompts (script, rework, week-episode) and spec 3.2 say so.
- **Accept:** 019's line is refused; "куме Степане" from Одарка passes; "мій кум", "куми" pass.
- **Tests:** `tests/test_writers.py`. No network.

### T71 — Every request to him is a question with the answers that work (his word 2026-12-17) · size S
- **Why:** "коли боту будь-якому з суміжних проектів потребується дія від мене, нехай він чітко
  визначає питання і дає варіанти відповідей, які його влаштують" (producer did the same, T44).
  The reel preview, the edit and reply previews ended in the post text, not a question; a
  reject asked for a note in bare text with `force_reply`.
- **Change:** `telegram.check_question`: a message with buttons has the question as its last line
  ending with "?" and 2-4 different answers of up to 40 characters; `send_message` and
  `send_video` refuse anything else, and a buttonless message whose last line asks something.
  `telegram.question` cuts the context, never the question. The reel preview asks "Погоджуєш
  ролик <id> до випуску?"; a reject asks "Що не так з <id>?" with three usual reasons (each a
  ready note for the rework) and "✍️ Своїми словами". Free words stay: the next message after a
  reject is the note (a reply is no longer needed), and words in reply to a preview reject it
  with that note. The edit and reply previews end in their question.
- **Accept:** a vague question (no "?" last, one or five answers, two alike) is refused before
  it is sent; a reason button rejects with its note; his own words still work.
- **Tests:** `tests/test_ask.py`, `tests/test_bot.py`, `tests/test_telegram.py`. No network.

### T70 — The чорт and Гнідко drawn, not photo faces (postpilot's finding, his "передавай" 2026-12-16) · size M · **done** (#122; accepted by him 2026-12-16)
- **Why:** since T45/T46 (#85, "faces cut straight from his sheets") `chort.svg` and `hnidko.svg`
  carry photo-real raster faces (`<image>` PNG in the SVG) next to flat cartoon heroes; on screen
  they read as the real Putin and Lavrov. TikTok's rules on AI-generated content forbid a realistic
  likeness of a public figure shown degraded or in a political message (the чорт with horns and
  tail promising "мир за три дні" is both): the reel can be taken down with a strike, strikes lead
  to a ban of @plitkivtsi, and political reels are often kept out of recommendations anyway. The AI
  label does not cover it. YouTube is looser on satire but the same risk zone. (Postpilot session
  2026-12-16, frames of 013, 016, 017; the rules as known, not re-read that day.)
- **Change:** the faces of `chort`, `chort-side`, `chort-back`, `hnidko`, `hnidko-side`,
  `hnidko-back` drawn as vectors in the style of Опанас and Одарка (flat fills, the same outline
  and eyes), no raster `<image>` in any hero SVG. The satire stays (spec 3.2, H6): recognisable by
  caricature traits only: the чорт's bald head, red tie, suit, manner; Гнідко's massive glasses,
  long face, manner. Sheets `art/drawn/sheets/*-views.png` rebuilt; poses and the rig keep working.
- **Accept:** he looks at the new sheets and says they are still the чорт and Гнідко; no hero SVG
  contains `<image`; the next political episode on TikTok has no photo face.
- **Tests:** a test that every `art/drawn/heroes/*.svg` has no `<image` element; the drawn-creature
  and rig tests pass (no network).

### T69 — A check newer than the approval does not stop the release (his "так" 2026-12-15) · size S
- **Why:** "чому кілька днів поспіль я отримаю повідомлення про зупинку щоденного циклу".
  Each stop had its own cause (06.12 /tmp full, 08.12 `claude` off PATH, 10.12 missed slot, each
  fixed then). 15.12: 017 was approved in the morning, T64 merged at 09:40 with a pose check, and
  at 19:08 the release refused 017's line 4 (Гнідко's `shrug`): "daily cycle stopped". The test
  `test_todays_episodes_still_validate` should have failed T64's PR, but it let any episode pass
  in the classic style, where Гнідко shrugs. 017 was fixed by hand (`c1468d5`) and released 19:30.
- **Change:** (1) the test checks an episode approved and not older than the last release in the
  shipped style only; the old leniency stays for released ones and the stale pilot 001.
  (2) `episode.fit_poses`: before release the cycle gives a line whose hero cannot take its pose
  `talking` (else `idle`), logs it, commits "content: fit poses <id>" and releases.
- **Accept:** with 017's shrug back and 017 approved, the test fails; the cycle releases such an
  episode with the pose fitted, no "daily cycle stopped".
- **Tests:** `tests/test_growth.py`, `tests/test_heroes.py`, `tests/test_cycle_stays_up.py`. No network.

### T68 — The Sunday episode: the week's whole story, 4-6 minutes (his "так" 2026-12-15, spec F19) · size L · **OK** (goes public)
- **Why:** his word: "Головне, щоб збірка вже несла якийсь смисл і доносила до глядача цілісну
  історію з розкриттям характерів героїв." Seven reels glued together are 2.5 minutes of
  separate jokes (013-017: 17-24 s each); a story needs what happens between them.
- **Change:** `hivewood week-episode` on Saturday: the writer gets the week's plan (T67) and
  the six released reels' scripts, and writes the long script: an opening that sets the week's
  question, the reels' moments in order (their lines kept as released), new scenes between them
  that show why each hero acts as he does, and a finale that answers the week's question (not
  in any reel). 4-6 minutes, every new line from the brain and through the authenticity check
  like a reel's; the same heroes, places and rules of spec 3 and 6 (no мат, no strong words in
  the first seconds). Voices HolosTTS as for reels. Shot plan from the director's long
  `lively-comedy` (director T27); until it exists, our own render. Vertical 1080x1920, chapters
  in the description at each moment. Preview to him in the bot on Saturday, his "так" before
  Sunday's release; postpilot publishes it to YouTube as a regular video (not Shorts), title
  `title_de.txt` as for reels, the AI label. If postpilot cannot publish a non-Short video,
  its task is written first.
- **Accept:** one real Sunday episode built from a planned week, 4-6 min, `hivewood check`
  passing, his "так" in the bot, published; `stats/` of the next day lists it with
  `format: long` and its watch time.
- **Tests:** the long script keeps every released line in order and adds an opening, bridges
  and a finale; a script under 4 or over 6 minutes goes back; a new line that fails the
  authenticity check goes back; the build of a fake week renders and passes `check`. No
  network.

### T67 — A week is one story: Monday plans it, each reel is a moment of it (his "так" 2026-12-15, spec F19) · size M
- **Why:** the Sunday episode (T68) can only tell a whole story if the week was written as one.
  Today each day's idea is picked alone.
- **Change:** `hivewood week-plan` on Monday morning, before the day's idea: from the viral
  research and the cast, the writer plans the week's story: a question or a trouble in the
  village, which heroes it shows from which side (what each wants, what each hides), six
  moments for Monday to Saturday, the finale kept for Sunday. Kept in `episodes/week-<iso
  week>.yaml`. The ideas job takes the day's moment from it; the reel stays a whole joke of 20
  seconds on its own (hook, payoff, loop) and passes the same virality bar. The political mix
  and the regulars of `growth.yaml` still hold over the week. A day's reel that fails its
  checks may leave the plan; the plan notes it and Sunday tells around it.
- **Accept:** the first week after merge has a plan on Monday and six reels that each name the
  moment they tell; the daily report says "тиждень: <питання тижня>, момент n з 6".
- **Tests:** a week plan has a question, heroes with their sides, six moments and a finale;
  the ideas job gets the day's moment; a reel that drops the plan is noted; the mix counts over
  the week. No network.

### T66 — The brain's free fallback takes jobs with tools too (his word 2026-12-15) · size S
- **Why:** the brain's T21 (brain PR #32): FreeLLMAPI now takes over jobs with tools too (write, WebSearch, WebFetch), when Claude is at its limit or logged out; his word 2026-12-15 «впровадити для всіх неуків в суміжних проектах».
- **Change:** the pinned brain moves from d27a319 to b6da77d (`pyproject.toml`, `uv.lock`).
- **Accept:** the full suite passes on the new brain; the next job that meets Claude's limit goes on (trace in `~/.local/state/brain/fallback.jsonl`, `"path": "claude"`).
- **Tests:** the suite itself (no network).

### T65 — The numbers name the plan they were shot from (the producer's finding, 2026-12-15) · size S
- **Why:** `export.py` writes `"plan_id": None` for every video, though every release since 013
  has `out/<id>/shotplan.json` with its id (`plan-013-20261211-lively-comedy-...`). The
  director joins numbers to its plans by that id, so in three weeks it learned nothing from
  Плітківці's numbers ("17 reels read, 0 made from a plan"; director T21, his word 2026-12-15).
- **Change:** the export reads the `id` of `out/<episode>/shotplan.json` when it exists and
  is a `shotplan/v1.x`, else `null` (releases before the director, a missing out folder).
  The next daily run rewrites the files of 013 onward.
- **Accept:** live `stats/` of 013-017 carry their plan ids and pass `producer.contracts`;
  `director learn numbers --summary` counts them as made from a plan.
- **Tests:** `tests/test_export.py`: id from the plan; no plan -> `null`; a broken plan file
  -> `null` with a warning, the export goes on. No network.

### T64 — A line takes only a pose its own hero has (the producer's finding, 2026-12-15) · size S
- **Why:** 017 went to our fallback render twice: `assets: lines[3] hnidko: unknown pose 'shrug'`.
  The writer may pick any pose of `cast.yaml`, and the episode check read the classic
  `rig.yaml` (Гнідко shrugs there), while the release draws from `rig.drawn.yaml`, where Гнідко
  has only `idle, talking` of the cast's poses (a horse has no shoulders to shrug).
- **Change:** chosen over drawing `shrug` for every drawn hero: the next hero with fewer poses
  would break the same way. `episode.rig_poses` reads the rig of `style.yaml`'s `heroes` (drawn or
  classic); `World.load` checks each line's `action` against it, so the writer's answer is sent
  back before voices or assets ("hero 'hnidko' cannot take pose 'shrug' (its poses: idle,
  talking)"). The writer's world block lists each hero's own poses; the script and rework
  prompts say a line's pose is one its own hero can take.
- **Accept:** no `render.fallback.txt` with "unknown pose"; `hivewood validate` refuses 017's
  line 4 as it stands.
- **Tests:** `tests/test_heroes.py` (drawn style refuses Гнідко's shrug, classic allows it;
  every pose the check allows is one the drawn rig has), `tests/test_writers.py` (the writer
  sees `hnidko: idle, talking`). No network.

### T63 — Who is whose, and Степан back in the frame (his word 2026-12-15) · size S
- **Why:** "чому чорт так панібратськи говорить до опанаса «Кум»… герої наші чортові не куми.
  Чоловік Одарки - Опанас. Степан - їх кум. я не бачу чомусь в роликах Степана." The cast named
  the heroes "кум Опанас" and "кум Степан" (also on screen), so the writer made everybody call
  Опанас "куме" (017: the чорт). Of episodes 009-017 Степан was in two, Опанас in six: the mix
  asked for "at least one core hero" and the writer reached for Опанас, who speaks for him.
- **Change:** spec 3.2 says who is whose; `cast.yaml` names Опанас and Степан without "кум" and
  gives each hero `who`; the script and rework prompts say only Опанас, Степан and Одарка say
  "куме" / "кумо" and only as кум and кума; `writers.kin_problems` sends back a line where the
  чорт, Гнідко or Гриць Якович says кум. New lever `growth.yaml` `cast.away: 2`: a core hero
  out of two episodes in a row comes back in the next one with room (regulars keep their own count).
- **Accept:** the next scripts have no "куме" from the чорт, Гнідко or Гриць Якович; Степан is in
  an episode at least every few days; the captions read "Опанас", "Степан".
- **Tests:** `tests/test_writers.py` (kin check, come-back rule, 60-episode run with a writer who
  favours Опанас keeps Степан in every 4 in a row). No network.

### T62 — Tests read their own levers, not the live `growth.yaml` (the producer's finding, 2026-12-14) · size S
- **Why:** the producer's weekly change `2026-12-14-hivewood` (lever `loop`, brief "loop-back")
  was refused by this repo's checks: `test_no_aims_without_growth_changes` blanked only the
  `flow` brief of the live file, and seven tests in all read the live values (length, bar,
  hashtags, the hero mix, the briefs). No lever the producer owns could move.
- **Change:** `tests/fixtures/growth.yaml` holds the levers as they were after T50
  (2026-12-09); every test that copied or read the live file reads it. The live file is still
  checked by `test_repo_file_is_valid_and_names_every_lever`.
- **Accept:** the full suite passes with every lever moved in range (release, length, bar,
  heroes, political, hashtags, all briefs) and with the live file as it is.
- **Tests:** the suite itself (no network). Done 2026-12-14.

### T61 — YouTube gets the episode's title (the producer's finding, 2026-12-13) · size S
- **Why:** 014 "Розумна колонка «Кума»" went to YouTube as "Плітківці · 12.12.2026". Postpilot
  takes the first line of `post_de.txt` or its first sentence when it fits 100 characters, else
  the account's dated default; 014's first sentence has 103. The release never sent the title,
  though postpilot takes `title_de.txt` (its publishing contract).
- **Change:** `release.publish` adds `title_de.txt` with the episode's title when it is not the id
  fallback and fits 100 characters; otherwise it is left out and postpilot's rule stands.
- **Accept:** the next release has `title_de.txt`; its YouTube Short carries the episode's title.
- **Tests:** `tests/test_release.py` (no network).
### T60 — The daily report carries numbers, not "no data" (his word 2026-12-13) · size S
- **Why:** the report for 12.12.2026 said "даних немає" in every line. YouTube Analytics answers a
  day two to three days late, so "yesterday" never has a row; the public counters, which the
  export already writes (T56), were not used; and the Shorts goal never showed because YouTube
  answers `creatorContentType` as `shorts`, while the code looked for `SHORTS`.
- **Change:** `build_report`: a video of yesterday with no Analytics row gets its public counters
  (views, likes, comments); the channel line is the last day Analytics answered within the week,
  with its date; `SHORTS` is matched in any case. `format_report` writes only numbers: what YouTube
  did not give is left out, never "даних немає"; the lag is named once when the channel day is
  not yesterday. The fixture holds YouTube's real `shorts`.
- **Accept:** the next morning report has the newest episode's views and the channel's last day,
  and the goal line with its number.
- **Tests:** `tests/test_stats.py` (no network).

### T59 — A reel is built once, not every 15 minutes (the producer's finding, his word 2026-12-12) · size S
- **Why:** on 2026-12-12 Claude's 5-hour limit ran out at 16:20 and 014 went back to our fallback
  render until 18:10. The cycle built the day's reel again on every tick from 07:00 to the
  release, approved or not: each build runs `beats` and the director, both on Claude, about
  40 times a day. That drained the limit, and the reel released was not the one he approved.
- **Change:** `DailyCycle._needs_build`: a reel is built when it has no video, or while our
  fallback made it and the preview is not sent yet (assembly tries again before he sees it).
  Once previewed, the video stays: what he saw is what is released. A rework builds itself.
  The Claude-blocked line says the reel was made by the fallback render.
- **Accept:** after the preview the journal shows no build of the day's reel until release;
  `video.mp4` keeps the time of the preview.
- **Tests:** `tests/test_cycle_stays_up.py` (no network).

### T58 — Heroes come and go as the story needs, more life and intrigue (his word 2026-12-11) · size M · **built 2026-12-11, awaits his look**
- Source: his word on the first drawn release (013): "получається дуже смішно, коли герої
  ходять як за тим вуйком що на сопілці грає для мишей. наші сценарії повинні бути в дусі
  ігрового кіно: ... герої можуть підходити і йти з локації коли того вимагає сценарій, а не
  ходити строєм ... додати більше живості і інтриги в сценаріях." (saved to the brain).
- Cause: T55 asked the director to walk every hero in on his first shot and out on his last
  (`beats.STAGING`), and our own render walked the whole cast in from the left and out to the
  right together (`render.staged`).
- Change:
  1. **The script decides.** A line takes `enter: true` (the speaker walks in just before it,
     only on his first line) and `exit: true` (he walks out right after it, only on his last);
     with two heroes or more, not all come in and not all go out (`episode.comings_and_goings`).
     Everyone else stands at the place from the first frame.
  2. **The writer is told** (`prompts/script.md`, `rework.md` and their schemas): staging as in
     a feature film (who is there when it starts, who comes in with news or trouble, who storms
     off or sneaks away; one or two comings and goings, some episodes none, never all at once),
     and intrigue (the hook opens a question, the answer held back until the turn, someone
     knows or wants what the others do not, nobody just stands and waits).
  3. **The director is told** only those: `beats` writes the action "<name> заходить." before an
     entering line and "<name> іде геть." after a leaving one; the context asks for walks only
     there, each from his own side, never all together. A hero the script moves but the plan
     never walks is logged (`assets.unwalked`).
  4. **Our own render** (the fallback) does the same: per hero `staging.heroes[who].in/out`
     frames; an entering hero walks in from the nearer edge during 60 frames put before his line,
     a leaving one walks out to the nearer edge while the others go on; the hook is no longer
     held back two seconds by a walk-in.
- Accept: his look at the next daily reel: the heroes are there or come and go when the story
  needs it, never in step; the scripts feel alive and hold a question.
- Tests: `tests/test_episode.py` (marks on the first and last line, never all in step),
  `tests/test_beats.py` (the actions around the lines), `tests/test_render.py` (per-hero frames,
  the hook not held back), `tests/test_drawn_parts.py` (context, `unwalked`). Stills of 013
  re-staged by hand (чорт leaves, Гнідко comes in) checked by eye.

## Order of work, track E

1. T39 and T50 (independent), then T40, T41, T42 in parallel.
2. T51 and T52 (with assembly T12-T15 and director T17), then T43 pilot: his look. Nothing past it before his word.
3. T44, then T45, T46, T47, T48.
4. T49 when all is ready and he says "так".

## Order of work

1. T01, T02, T03, T04 (no accounts needed).
2. T07, T09, T10, T14, T11 in parallel with H3-H6.
3. T08 (after H5), T06, T13, T12 (after H6), then **T15 pilot**.
4. T05, T16, then T00 and T17 (after H1, H2 and postpilot), T18, T19.
5. T20 and T21 when there is data.

### T56 — Own numbers must be the channel's own (the producer's finding, his word 2026-12-11) · size M
- **Why:** the stats export wrote zeros for @plitkivtsi: every query used `ids=channel==MINE`,
  which answers for the token's own channel "shemchuk". For 1-8 December Analytics gave 384
  views (shemchuk's 402) while the public counters of Плітківці show 6 358 on ten videos.
- **Found:** both channels belong to one Google account; Плітківці is a brand channel, and a
  personal-mode OAuth client refuses its identity (`client_user_mismatch`). The existing token
  reads it by id: `ids=channel==UCN2eJhawT5VpakXUYizN_Kg` gave 4 623 views for 1-8 December.
  So no new consent; `channels.list?mine=true` is no check (needs another scope, names shemchuk).
- **Change:** (1) every query names the channel id; `verify_channel()` runs one such query before
  the first one (export, daily report, weekly note) and a refusal raises `WrongChannelError`:
  nothing is written, and he gets one Telegram line a day. (2) With no Analytics row for a video,
  `stats/v1.2` totals come from the public `statistics` (views, likes, comments) with
  `totals.source: public`, `engaged_views` null; nothing is written as 0.
- **Accept:** `hivewood stats` rebuilds `stats/` for 002-011 and `producer numbers --project
  hivewood` shows the real views.
- **Tests:** `tests/test_export.py`, `tests/test_stats.py`, `tests/test_bot.py` (recorded
  answers, no network).

### T57 — A logged-out Claude reaches him, not only the journal (the producer's finding, his word 2026-12-11) · size S
- **Why:** on 2026-12-11 Claude Code was logged out from 16:04 on; every 15 minutes the cycle
  logged `assembly path failed ... BrainAuthError` and rendered with our own render, and he
  heard nothing until he asked why the day's reel was late.
- **Change:** a `StageError` carries `blocked`, the line for him, when beats failed because Claude
  is logged out or out of its usage limit. The daily cycle sends it once a day (marker
  `work/telegram/claude-blocked-<day>`), saying that the reel is made by our fallback render.
  An ordinary fallback stays as before: a note in the preview, no extra message.
- **Accept:** a logged-out Claude during the build gives exactly one Telegram message that day;
  the build still goes on with our render.
- **Tests:** `tests/test_build.py`, `tests/test_cycle_stays_up.py` (no network).

### T73 — Sound and music from ElevenLabs, by its quota (producer T49, his word 2026-12-18) · size M · **built** (#128)
His words: Hivewood starts using ElevenLabs. Its share is 30% of the month's credits
(`producer eleven`; history-en goes first). Needs assembly T23 merged.
- Every episode gets a music bed (`assembly music`) and, for a plan sound none of the nine
  synthesized sounds fits, a generated one (`assembly sfx`); files and their `*.gen.json`
  stay under this checkout, so the producer counts them as Hivewood's.
- The heroes' voices and lines do not change: ElevenLabs gives sound and music only.
- **Never a failure:** every generated asset has its `fallback` (one of the nine, or no
  bed); a quota run out or an API refusal gives the fallback and the daily build goes on.
- **Tests:** a build with the quota file saying 0 left renders with the fallbacks; a build
  with credits uses the generated files.

### T74 — The bot gives back the voices' memory (his word 2026-12-19) · size S · **built**
His words: "перезапусти, взнай причину і виправ проблему". The bot held 1.4 GB in swap all
day: the daily build voiced the lines in the bot's own process, and HolosTTS (torch and the
model, peak ~1.6 GB) stayed there after the build.
- The cycle voices with `voices.run_apart`: `run` in a spawned child process, which gives
  all its memory back when it exits. `hivewood voices` by hand is unchanged.
- **Tests:** a CastError in the child reaches the cycle as a CastError; torch never enters
  the bot (checked by hand on 021: 6 clips, `torch` not in the bot's modules).

### T75 — Every sound from ElevenLabs, the music louder (his word 2026-12-20) · size S · **built**
His words: "перестань використовувати старі згенеровані звуки, особливо пердячі. маєш елевен
лабс, генеруй які потрібно. і ще одне: музики майже не чути, зроби в подальшому голоснішу".
- The nine synthesized sounds (`src/hivewood/sfx.py`) are gone, from assembly's reels and our
  own fallback render alike. The nine ids stay (the writers' `sfx`, the director's list) and
  get ElevenLabs prompts in `sounds/eleven.yaml`, beside T73's eleven.
- A plan sound the catalogue lacks (by id or `sounds/match.yaml` words) is made from its own
  text the same way: made once into `generated/sfx/`, reused with no call.
- Not made (no key, no quota, refused): the reel goes without that sound (assembly skips a
  generated file not there); no fallback to the old sounds.
- Music: the beds came out as loud as the voices (mean -18.6 dB vs -17.4 dB) and assembly's
  defaults put them -18 dB, -28 dB under a line. Now `gain_db: -6`, `duck_db: -4`
  (`sounds/eleven.yaml` `music`, one place to tune).
- Costs measured on 021-022: a bed ~12.5 credits/s (296 for 24 s), a sound ~10 credits/s.
- **Tests:** `tests/test_eleven.py` (0 left: every sound named, none made, no old file, no
  music; with credits: the files and the bed's levels), `tests/test_timing.py` (our render
  takes a made sound, drops one not made).

### T76 — Any sound at all (his word 2026-12-20) · size S · **built**
His words: "чому ти так доєбався до цих звуків, ти ж можеш тепер рендити будь який звук, коли
тобі завгодно, навіть свист рака на горі".
- No list of sounds any more: the director gets no `--sounds`, the writers are told "any
  sound, a few words in English" (`writers.SFX_NOTE`, `prompts/script.md`), the episode check
  takes any `sfx` with English words up to 60 characters. `sounds/sounds.yaml` and
  `sounds/match.yaml` are gone.
- A sound is the catalogue's (`sounds/eleven.yaml`, tuned prompts for common ids) by id,
  else made from its own words; made once into `generated/sfx/`, reused with no call.
- Also: pytest keeps only a failed test's tmp folder (the 7.5 GB tmpfs `/tmp` filled up again
  on 2026-12-20 and broke a run of ElevenLabs calls).
- **Tests:** `tests/test_episode.py`, `tests/test_eleven.py`, `tests/test_build.py`.

### T77 — New voices from free engines, by his audition (his word 2026-12-21, F35) · size M · **built**
His words: "пошукай якісь безкоштовні бібліотеки ... тим більше що нам потрібно буде
переозвучити героїв фабрики".
- Searched (producer, 2026-12-21): HolosTTS (MIT, in use; unused presets give new mixes),
  `tts_uk` (egorsmkv, MIT code, RAD-TTS++ and Vocos, 44.1 kHz, voices tetiana, lada, mykyta,
  F0 and energy control, light on CPU). Not fit: KugelAudio (MIT, Ukrainian, but 9.3 B
  parameters, ~19 GB, over this machine's 14 GB RAM, no GPU), VoxCPM2 (no Ukrainian),
  OmniVoice (CC-BY-NC), XTTS (non-commercial). Check `tts_uk`'s model licence before use.
- `voices.py` gets a second engine (`tts_uk`), a base names its engine; HolosTTS stays default.
- `hivewood audition <role>` makes up to three takes of one test line per role (narrator,
  Пилип, Бзинька, Медунко, Сірий, Колючка) from presets no hero uses, sends them to him with
  buttons (T71), his pick goes into `characters/cast.yaml`.
- A check refuses two roles with the same base or Volodymyr's clone outside Опанас.
- **Tests:** `tests/test_voices.py` (engine choice, unique bases), the audition with a fake engine.
- **Licence checked 2026-12-21:** `tts_uk` code MIT (RAD-TTS code NVIDIA MIT, Vocos MIT, text
  processing MIT), weights `Yehor/radtts-uk` Apache-2.0 (voices from `speech-uk/opentts-*`,
  Apache-2.0), vocoder `patriotyk/vocos-mel-hifigan-compat-44100khz` MIT, the `langtech-bsc/vocos`
  fork MIT. Commercial use allowed. One risk: the vocoder was trained on a private set of
  Ukrainian audiobooks, its rights undocumented. Measured: ~2.3 GB RAM, real-time factor ~0.2.
- **Built:** `voices.Engines` routes a base to HolosTTS or `voices.TtsUk` (weights cached in
  `~/.cache/hivewood/tts_uk`); `cast.yaml` `roles` hold picked voices with an inline base;
  `hivewood audition <role>...` (`audition.py`, roles in `characters/audition.yaml`) sorts
  unused HolosTTS presets by measured pitch, sends three takes per role, buttons pick or ask
  for three others; the pick is committed as content.

### T78 — The narrator (his word 2026-12-21, F32) · size M · **built**
- The script schema gets `narrator` lines (`who: narrator`): one at the start, at most one in
  the middle, one at the end; the writer is told what each does (who/where/what, bridge,
  payoff). The hook rule (first ~5 words, 2 s) holds for the first spoken line whoever says it.
- Voiced with the narrator's base (T77), captioned like a line, no hero on screen speaks it:
  the director and assembly get it as voice-over (no mouth, no pose). The Sunday episode
  (T68) keeps a reel's narrator lines in its moment and may add its own in the bridges.
- **Tests:** schema and check (count, place), voicing, the plan has no speaker for it.
- Depends on: T77 (the voice; a stand-in base until he picks, marked `stand_in`, not published).

### T79 — Heroes improvise (his word 2026-12-21, F33) · size S · **built**
- `characters/flavour.yaml`: no shares; Опанас at least one `his` line per reel, others free.
  `brain.flavour` keeps checking sources of flavoured lines, мат and the edge limit.
- `prompts/script.md`, `rework.md`, `week-episode.md`: the story and clarity first, sayings
  only where they fit; the review's flow criterion (F30) weighs whether a viewer with no
  context follows the story.
- **Tests:** `tests/test_writers.py` (a reel with one `his` line and plain lines passes; none
  from Опанас fails).

### T80 — The factory's heroes and places come to Плітківці (his word 2026-12-21, F34) · size M · approved 2026-12-21
- Cast: `pylyp`, `bzynka`, `medunko`, `siryi`, `koliuchka` in `characters/cast.yaml` with the
  character of spec 3.2; their drawn sheets and rigs from the factory's `characters/drawn/`
  (he holds the rights; the factory's content licence is his to waive for his own project),
  rights label `ai_generated` (F29), a pose check like T64. Бзинька flies (no walk).
- Places: the factory's `art/drawn/scenes` for apiary, queen-lab, wintering-cellar, workshop,
  veranda, hut (as `pylyp-hut`), fair (as `honey-stall`), den, in `scenes/scenes.drawn.yaml`
  with Ukrainian names. The modern screens in them stay (modern life walks in, 3.3).
- The ideas, week plan and mix (3.4) know the new heroes; no new hero crowds out Опанас and
  Степан (the core-hero rule stays).
- CLAUDE.md and BRIEF: the old "beekeeper cast must not influence" is lifted (done with the spec).
- **Tests:** cast and scenes load, every hero has a rig and a voice, every place a picture.
- Depends on: T77 for publishable voices.

### T81 — Guest heroes by need (his question 2026-12-21, F36) · size M · after T77-T80 · approved 2026-12-21
- A script may add one `guest` (name, look in words, voice hint). The build draws it from the
  villager rig with new colours, hat, beard, clothes (no photo, T70), gives it an unused
  preset mix, and checks it like any hero. Every guest goes into the jar
  (`characters/guests.yaml`, art in `art/drawn/guests/`; his word 2026-12-21, replacing "kept
  only in that episode, he may keep it by button"); a later script brings one back by its key.
- **Tests:** a guest builds and passes the pose check; two guests are refused; a guest of the
  jar comes back with the same look and voice.

### T82 — A plan sound we cannot play stops the build by name (2026-12-23, after T76) · size S · **built**, the stop replaced by T89
The plans of 023-025 gave shot sounds in Ukrainian ("тихий тріск печі"): assembly's
`sound_id` spells them empty, its check refused the render, and the build only logged "plan
sounds that fit none of ours" before failing in assembly with a reason that names `''`. The
director's prompt was fixed in its T29 (English sounds; live clone 031edde).
- After `assembly sfx`, every shot `sound` of the plan must spell an id and be made in
  `generated/sfx/`; else the build stops with `StageError("sounds", ...)` naming each sound
  text and why (no id: not English words; not made: ElevenLabs gave nothing), before assets
  and render. The fallback (our render, the note in the preview) goes on as for any stage.
- The warning "plan sounds that fit none of ours" is gone (that case is now the stop).
- **Tests:** `tests/test_build.py` with the real 025 plan
  (`tests/fixtures/director/shotplan.025.json`): stage `sounds`, every Ukrainian text named,
  no render; a plan whose sounds are made goes on to the render.

### T83 — Free cast: no rule of who appears or when (his word 2026-12-23, F37) · size M · approved 2026-12-23 · **built**
The factory's heroes (T80: Пилип, Бзинька, Медунко, Сірий, Колючка) have been in no episode:
the mix filled every seat (Одарка always, two core heroes, the чорт or Гнідко in 3 of 4,
Гриць Якович in 4 of 6, max 4), and the ideas prompt let them in only "as guests of the core
heroes' story". 021-025 had only the old seven. His word: "зняти правила коли і хто
появляється, дати режисеру повну свободу".
- `growth.yaml`: `political`, `regulars`, `cast.always`, `cast.core`, `cast.two_out_of_4`,
  `cast.away` go; `cast.max_on_stage: 4` stays (the stage, not a rule of who). `growth.load`
  accepts a file without them; the producer's levers (`heroes` lean) keep working.
- `mix.py`: the `Need` (kind, has, lacks, core_min, the note on the next episode) is gone or
  reduced to the stage limit; ideas, scripts, reworks and the week plan are no longer sent
  back for the mix. The Sunday episode follows the same.
- Prompts (`ideas.md`, `script.md`, `rework.md`, `week.md`, `week-episode.md`): the whole cast
  is offered on equal terms, chosen by the story; "Опанас and Степан still carry the show" and
  "as guests of the core heroes' story" go. Political or plain is the story's choice.
- Assets, rigs, voices for all twelve heroes are already there (T80); check that a script
  with Пилип and Бзинька at the apiary builds through assembly (a dry build, no release).
- **Tests:** an idea with only new heroes passes; an idea with 5 heroes is refused (stage);
  no test asks for the чорт, Гнідко, Одарка or Гриць any more; the old mix fixtures removed.

### T84 — Places rotate (his button 2026-12-23, F38) · size S · approved 2026-12-23 · **built**
023-025 were all in the хата, though 28 drawn places are on the writer's list.
- The script and rework jobs are told the places of the two episodes before (from
  `episodes/*/episode.yaml`) and may not take them; `validate` refuses a script that does
  (times of day count as one place: `hata-*` is the хата).
- The week plan spreads its days over different places.
- **Tests:** a script in the place of yesterday's episode goes back; another place passes;
  `hata-dawn` after `hata-golden-evening` goes back.

### T85 — A new place drawn by need (his button 2026-12-23, F38) · size L · approved 2026-12-23 · **OK** for the engine
- First (his rule: search before building): find ready ways to draw a place in the show's
  look (his pictures in `art/reference/scenes/` as the style), free first, each with licence
  for commercial use and cost; ask him with buttons which one (`hivewood` bot or the
  producer's `producer ask`). Nothing is built before his pick.
  **His pick (button 2026-12-23 16:14): our own computer, free** (SDXL + IP-Adapter, his
  pictures as the style; open licence, commercial use allowed). Offered: Gemini 2.5 Flash
  Image (~$0.04), FLUX.1 Kontext pro ($0.04), Claude SVG (free, flat). No GPU, 14 GB RAM:
  10-20 min a picture on the CPU, never while the build voices or renders.
- Then: a script may give `new_place` (key in latin, name in Ukrainian, a short look in
  words); the build draws it with the picked engine, makes the 1080 x 1920 canvas like
  `tools/drawn_locations.py` (one layer and `still.png`), adds it to `scenes/scenes.drawn.yaml`
  with rights, commits it with the episode, and a later script takes it by id. At most one new
  place per reel. If drawing fails, the script takes a place of the list (no stop of the day).
- The preview names a new place so he sees it first.
- **Tests:** a fake engine gives a picture: the place is in the list and art folder, `assembly
  check` passes with it; a failing engine falls back to a listed place; two new places are refused.
- **Built (2026-12-23):** `new_place` in the script is `key`, `name`, `look` (English words for
  the engine, at most 300 characters, nobody in it) and `instead` (the listed place the story
  falls back to; it rotates like any scene). `new_place.draw` runs first in the cycle's build,
  before the voices (and at the top of `build.make` for `hivewood build`), in a niced child
  process (`place_engine.py`: Stable Diffusion 1.5 float32 + IP-Adapter, four of his morning
  pictures as the style, 576 x 576, 25 steps, ~10 min; SDXL was tried first and cannot run on
  this computer: no bfloat16 in the CPU, 14 GB RAM, it swapped and did not finish one step in
  8 min); `place_art.py` is the canvas shared with
  `tools/drawn_locations.py` (his places stay byte for byte). The new place is listed at the end
  of `scenes`, its record in `new_places` and its rights in `rights_by_scene` (SD 1.5: CreativeML
  OpenRAIL-M, IP-Adapter: Apache-2.0); the fingerprint is written anew and the cycle commits
  it with the episode at once. A failing engine: `scene` becomes `instead`, `new_place` is
  dropped. The preview's first line names the new place or the failure (`out/<id>/place.note.txt`).
  Weights: `places` extra (diffusers, transformers, accelerate), ~4.5 GB in the HF cache.


### T86 — Степан in a grey coverall with a moustache (his word 2026-12-24) · size S · **built**
- His word: Степан could not be told from Опанас (both had goggles and a white shirt). Степан
  now wears a grey coverall (collar, buttons, chest pocket with a pencil, belt) and a dark
  moustache, goggles kept; `tools/drawn_humans.py` `stepan()`, then `tools/drawn_knees.py`.
  Rig and part ids are unchanged.
- Guests of his build (T81) are repainted from his old look, frozen in
  `art/drawn/bases/stepan*.svg` (`guests.BASE_ART`), so guests do not wear his coverall.
- **Tests:** Степан's art has the grey cloth and moustache and no white shirt; the base keeps
  shirt and apron; every guest test passes on the base. Also fixed: the places test made an
  episode 026 that now exists for real.

### T87 — Reels over a minute for TikTok (his pick 2026-12-25, F10) · size S · **built**
- His word: the length must suit TikTok and be over 60 s. Checked: TikTok's Creator Rewards
  Program counts only videos of at least 1 minute (US terms, 2026); a video of exactly 60 s
  is borderline. His pick (button 2026-12-25): **62-90 s** (Shorts and Reels take up to 3 min).
- `growth.yaml` `length` 62-90 (hard bounds now 8-180), `growth.TODAY_LENGTH` and spec F10
  follow; `hivewood timing` refuses a timeline and `hivewood check` a video outside it, so a
  short reel never reaches the queue. Script, rework and week prompts ask for 10-16 hero lines
  and 65-80 s spoken.
- **Tests:** a 61 s video fails `check` by `duration`, 70 s passes, 91 s fails; the repo's
  growth file is valid; today's values add no note to the prompts.

### T88 — The narrator speaks as much as the story needs (his word 2026-12-25, F32) · size S
- His word: the reels grew longer (T87), so the narrator gets more time; no limit on the
  number or length of his lines; the video must make sense and meet the standards.
- `episode.narration` keeps only: the narrator opens the reel and has the last line. The
  "one bridge at most" check goes. Script, rework and week prompts drop "2-3 lines", "one
  sentence", "one bridge", "never more than one in a row": he speaks where the story needs
  it (sets the scene, passes time, says what a viewer would miss, comments with a wink).
  Heroes take 8-16 lines (was 10-16) so his time fits 65-80 s. The hook rule stays: line 1
  about 5 words, under 2 s.
- **Tests:** a reel with three narrator lines in the middle and a long closing line passes;
  a reel without his first or last line still fails.

### T89 — One lost sound never costs the reel assembly (his word 2026-12-25) · size S · **built**
- What happened: ElevenLabs made 10 of the 11 sounds of 027 and refused one ("faint liquid
  slosh"; the same call made it an hour later). T82 stopped the assembly path for it, the
  preview hour had passed, so the first try was the last and he got our fallback render.
- `eleven.make_sounds` asks once more for what the first call left unmade; the reason
  `assembly sfx` / `music` prints for a file not made goes to the journal (it was thrown away).
- `build.mute_unplayable` replaces T82's stop: a plan sound that spells no id or was not made
  is taken out of its shot, the reel goes through assembly, and the preview says which sounds
  are missing (`out/<id>/sounds.note.txt`).
- `build.make` tries the assembly path twice before our own render, unless Claude is blocked.
- **Tests:** one sound not made: assembly renders, only that shot is silent; a sound refused
  once is asked for again, alone; the real 025 plan (Ukrainian sounds) goes through assembly;
  a render that fails once gets its second try.

### T90 — A long reel fits 62-90 s with every word kept (his word 2026-12-25, F10) · size S · **built**
- The first script of the new length was voiced at 91.5 s, and `timing` refused it: the daily
  cycle would have stopped there every day. The prompts promised 2.5 words per second, our
  voices say 2.1; the review still gave full marks (V5) only to 10-20 s.
- His word: a finished script is never cut. One reel for TikTok, YouTube, Instagram and
  Facebook: 62-90 s stays (Facebook's API takes no more than 90 s, postpilot refuses more).
- `timing.fit` (the cycle's build): a reel outside 62-86 s (4 s are kept for the director's
  silent shots) is voiced again at the `tempo` that fits, 0.92-1.1, written into
  `episode.yaml`; further off, the cycle tells him the length and changes nothing.
- `writers._length`: a script or a rework is counted (0.082 s per character) while it is being
  written and goes back to the writer outside 62-86 s (62-82 s since T93).
- Prompts say 2.1 words per second, 140-170 words; V5 of the virality model is 62-90 s.
- Known: the Sunday episode voices a reel's lines at the plain tempo, so its shots stretch by
  the reel's few per cent.
- **Tests:** 027's numbers fit by tempo alone; 35 s and 115 s are refused, not squeezed; `fit`
  changes only `tempo`; a script of 30 s or 100 s goes back to the writer.

### T91 — The preview of a long reel reaches him (his order 2026-12-25) · size XS · **built**
- 027 is 88.6 s and 20 MB (the reels before it: 6-8 MB). The bot gave a stalled write 10 s, so
  `sendVideo` failed with `WriteTimeout`; by hand the same file took 52 s.
- `telegram.UPLOAD_TIMEOUT`: videos and audio get 120 s per write and 180 s for the answer.
- **Test:** the upload calls carry the long timeout, a text keeps the short one.

### T92 — The preview looks like a phone video (his word 2026-12-25) · size S · **built**
- Over about 10 MB Telegram reads no size from a bot's video and shows it as a square with no
  frame. 027 (1080x1920, 20 MB) was the first reel that heavy; the file itself was right.
- `telegram.video_shape`: `sendVideo` carries width, height, length and a 320 px frame.
- His plain message to the bot, not a reply to the video, was dropped in silence. Now it is kept
  in `work/queue-notes/loose.txt` and he is told how to reject; the reel's state is unchanged.
- **Tests:** a tall reel goes with its size and a JPEG; a file ffmpeg cannot read still goes; a
  plain message is kept and rejects nothing.

### T93 — Every reel asks for a like and a subscription (his word 2026-12-25) · size S · **built**
- `assets/outro.mp4` (4 s, Бзинька, made by `tools/make_outro.py`) is appended to every
  finished video, after either renderer (`hivewood.outro`); a tag keeps a rebuild from adding it twice.
- The 90 s limit holds for the whole video, so the script's part ends 4 s earlier; 62 s stays.
- **Tests:** appended once, the clip's length matches the code, a missing clip fails.

### T94 — A failed release does not lose the reel (his word 2026-12-25, F16) · size S · **built**
- 027 did not release at 19:13: `gh release create` failed and its error was thrown away.
- The upload is tried three times (pauses 10 and 30 s); `gh`'s error goes to the journal.
- A draft left by an interrupted upload is deleted and uploaded again: postpilot never sees a
  draft, so it no longer counts as released.
- An approved reel not released on its day goes out on the next one, at the first tick.
- A release failure no longer stops the rest of the cycle; he hears of it on the third failed
  tick in a row, not the first.
- **Tests:** retry keeps the error, three uploads at most, a draft is replaced, yesterday's
  reel goes out and an older one does not, one alert on the third failure.

### T95 — The bot hears him while it works (his word 2026-12-25) · size S · **built**
- Ticks and his taps shared one worker: during a build or a release a tap waited, Telegram
  refused the late answer ("query is too old") and the same tap was replayed again and again.
- The poller handles taps and messages itself; the clock's work runs in its own thread.
  `locks.py` keeps `queue.yaml` and git to one writer. A refused button answer only logs.
- `gh`'s error of a failed edit or reply release goes to the journal.
- Known: "🔁 Інші три" of a voice audition still synthesizes in the poller, a few minutes.
- **Tests:** a tap is handled while the tick runs; a late answer keeps the decision; the
  journal has `gh`'s error.

### T96 — Fallback render only on his tap, assembly rebuild at will (his word 2026-12-25, F39) · size M · **built**
- His words: "запасну збірку використовувати лише з моєї згоди. а я маю мати право заставити
  перезбирати асемблер ще скільки потрібно разів."
- Replaces T36's automatic fallback. When assembly fails after its tries, `build.make` renders
  nothing else; he gets the reason, with "🔁 Зібрати ще раз" and "🧩 Запасна збірка". The
  second is consent for this episode and this build only. Nothing is released meanwhile. A
  blocked Claude is the same case. The Sunday episode follows the same rule.
- No tap for an hour (his word 2026-12-25; the hour is ours, one setting): assembly builds
  again by itself, and so on each hour until it succeeds or he taps. After every three further
  failed tries the message is sent again (his word 2026-12-25); success sends the usual preview. Time alone never starts our own render.
  The wait survives a restart of the bot.
- Every preview also gets "🔁 Перезібрати": assembly runs anew, any number of times; voices and
  sounds already made are not paid for twice. The new preview needs its own approval, the old
  one's buttons no longer act. Not after the release.
- A rebuild runs beside the poller (T95), one at a time per episode; a second tap says it is
  already building.
- CLI: `hivewood build` never falls back by itself; `--renderer own` typed by hand is consent.
- **Tests:** a failed assembly leaves no video and sends one question; a tick before the
  hour builds nothing, a tick after it builds through assembly once, the reminder comes after
  three more failures; the own render runs only after his tap; rebuild works three times in a row and a
  stale approval releases nothing; a released episode refuses a rebuild.

### T97 — The render leaves him his desktop (his word 2026-12-26) · size S · **built**

The user service runs with `Nice=10`, `CPUWeight=50`, `CPUQuota=800%`; everything it starts
inherits them. A build may take longer and stays within its timeouts.

- **Tests:** the unit file carries the three limits.

### T98 — His note never costs him the reel (his word 2026-12-26) · size S · **built**

- On 028 he wrote that Одарка was not seen. The writer rewrote the story, the new video
  averaged 29.987 fps, failed the check, was dropped unseen, and another episode was written.
- A note only about the picture keeps every word: the reel is staged and rendered anew.
- A rework whose text fails brings the old reel back. A failed build or check waits for him
  with the buttons of T96. Nothing is dropped without his second rejection.
- The finished plan is made watchable (`staging.py`): no `insert` (assembly crops a body to
  a hand), no empty frame, the speaker is never behind the horse, in the background or absent.
- The frame rate may differ from 30 by 0.05.
- **Tests:** `test_staging.py`, `test_rejections.py`, `test_check.py`.

### T99 — The week's plan is not lost to one failure; a folder of each platform (his word 2026-12-27) · size S · **built**

- The first Sunday episode (2026-12-27) was never made: on Monday 2026-12-21 the week's plan
  failed once (`ClaudeError`), was not asked again, and Saturday passed silently.
- The plan is asked twice, then again on Tuesday and Wednesday; the days gone are `left`. If
  Wednesday fails too he is told that Sunday has a reel. The journal carries the real error.
- Each release is also copied to `YouTube/` and `TikTok/` inside `HIVEWOOD_SEND_DIR`; a long
  episode to `YouTube/` only. Hivewood does it, not postpilot: postpilot runs on GitHub and
  cannot reach his desktop.
- **Tests:** `test_week.py`, `test_release.py`.

### T100 — Two versions of a reel: short for YouTube, long for TikTok (his word 2026-12-27, F10) · size L

- **Why:** 21-29 s reels got about 1 000 views each on YouTube, the first two of 83-89 s got 218
  and 249 (2026-12-27). TikTok pays only for videos over a minute. One length cannot serve both.
- **Change:**
  - The writer writes the 62-90 s script and marks its short version, `short`: the numbers of
    the lines that make a whole joke of 20-30 s by themselves (the hook first, the payoff, the
    loop). Counted and reviewed like a script; no new words.
  - The short version is a build of its own (beats, director, assembly) with the same voice
    clips, never a cut of the long video. One render at a time (T97).
  - One preview message carries both; his one "так" approves both.
  - Two releases, postpilot unchanged (manifest `channels`): `reel/<id>` to TikTok, Facebook and
    Instagram, `reel/<id>-short` to YouTube. A rerun never releases one twice.
  - `stats/` of a YouTube video names the short version's plan, timeline and length; replies
    and edits (T36) aim at the release its video came from.
  - `YouTube/` in his send folder gets the short version, `TikTok/` the long one.
  - The Sunday episode tells its moments from the short versions: six reels of 62-90 s are
    6-9 minutes alone, over its 4-6.
- **Parts** (one PR each, ADR 010):
  - **T100a** the script: the writer flags the lines (`short: true`), the code keeps their
    numbers in `short`, counts 18-24 s and the review marks the short version by itself.
    **built**
  - **T100b** the build: `<id>-short` under `work/`, the long version's voice clips and music
    bed (no second ElevenLabs bed), its sounds only (T100c), a check at 20-30 s; a missing
    version is built alone.
    **built**
  - **T100c** one preview with both, two releases, `YouTube/` and `TikTok/` folders. Also the
    Ukrainian pair for a `long` release: postpilot refuses the Sunday episode without it.
    **built**
  - **T100d** `stats/`, replies and edits by the YouTube release; Sunday from the short versions.
    **built**
- **Accept:** one real episode seen by him in both versions and out on both platforms.
- **Tests:** a `short` without the hook or payoff, or outside 20-30 s, goes back; both releases
  carry their own channels; a half-done pair is finished, not repeated; a week of long reels
  fits a Sunday episode. No network.

### T101 — The daily report says what it means (his word 2026-12-27, F17) · size S · **built**

- His word: few numbers, only the conclusion: how a video behaves and the trend of the efforts.
- `verdict.py` reads `stats/`, exported just before: a line for each of the last three reels, the
  trend of the last five against the ten before, the seconds where the most viewers leave.
- The counters' report is gone; the weekly note is kept for the producer and no longer sent.
- **Tests:** `test_verdict.py`, `test_bot.py`.

### T102 — A folder of each platform in his send folder (his word 2026-12-27) · size S · **built**

- His word: every reel is laid out in three folders, for TikTok, YouTube and Instagram, and goes
  to postpilot as before.
- `Instagram/` replaces the copy in `HIVEWOOD_SEND_DIR` itself (T37, T99); the 30 files that lay
  there were moved into it, names kept. The short version goes to `YouTube/`, the long one to
  `TikTok/` and `Instagram/`; Facebook takes the file of `Instagram/`. The Sunday episode goes to
  `YouTube/` only. Releases and postpilot are unchanged.
- **Tests:** `test_release.py`.

### T103 — Made melodies in turn, not a new one for each reel (his word 2026-12-27, F31) · size M

- **Why:** a bed took about 1 000 of a long reel's 1 500 ElevenLabs credits, and the Sunday
  episode would buy 3 000-4 500 at once; Hivewood's share could not carry it. The plan's terms
  allow 17 minutes of new music a month, a bed a day is 40. Our views show no gain from music
  (YouTube medians: 1 017 without, 966 with; few reels). His word: never save on the sounds.
- **Parts** (one PR each):
  - **T103a** `melodies.py`: the melodies live in `generated/music/` (`<mood>-<n>.wav`, local);
    a reel plays the one not heard the longest, Sunday those of its week's reels one after
    another, joined by ffmpeg, no call. The beds of 027-030 are `playful-1`..`playful-4`.
    **built**
  - **T103b** `leftover.py`: in the last 3 days of the credits' month, one a day, a melody of
    another mood (uneasy, tender, festive) from what the sounds of the days left will not need,
    within the plan's 17 minutes; a script may name its mood (`music`) once there is more than
    one. **built**
- **Producer:** its T53, Hivewood 60% of the credits, history-en 30%.
- **Accept:** reel 031 plays `playful-1` with no music credits spent; the Sunday episode of
  2027-01-03 plays the melodies of its week.
- **Tests:** `test_melodies.py`, `test_leftover.py`, `test_eleven.py`, `test_short.py`.

### T104 — The writer sees the heroes of the Енеїда (his word 2027-01-01) · size S · **built**

- **Why:** he asked why Котляревський's lines are never used. The 130 lines lie in the brain's
  folk library since 2026-12-20, but `pick` took them for anecdotes, so hardly one reached a
  prompt; and since T79 no folk line is asked for, so 024-035 have none from any source.
- **Change:** the pinned brain moves from b6da77d to 18642a7 (its T25): 12 replies of heroes in
  every script, rework and Sunday prompt, with who says each to whom and when. His choice: they
  are only shown, F33 stays, a reel without one passes.
- **Look back** after about ten reels (036-045): how many carry `folk:` marks. Still none: ask
  him again whether a reel should hold one.
- **Tests:** `test_writers.py`.
