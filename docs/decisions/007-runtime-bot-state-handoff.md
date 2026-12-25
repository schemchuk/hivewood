# 007. Runtime, bot, state and handoff to postpilot

Status: ACCEPTED (2026-11-28)

## Context
Spec 4 and F12-F16: buttons on Volodymyr's phone, a daily report, publishing through
postpilot, never twice. The factory runs one systemd user service with a Telegram bot (factory
ADR 006), keeps state in git (ADR 007) and hands reels to postpilot by GitHub release
(ADR 011, contract v2).

## Decision
1. One systemd user service `hivewood`: Telegram poller, a clock (every 15 min and on wake,
   catches up after sleep), one worker for long jobs. Amended 2026-12-25 (T95): his taps and
   messages are handled by the poller at once, not behind the long jobs; the two threads share
   one lock for `queue.yaml` and git.
2. Its own Telegram bot (token in `.env`), only Volodymyr's user ID allowed. Buttons: approve,
   reject (asks for a note), autopilot on/off. The first 10-20 episodes need approve (F14);
   until then the autopilot button is hidden.
3. State in git: `queue.yaml`, `episodes/`, `research/`; the service commits with `content:`
   messages. Telegram offset and caches stay local.
4. Handoff: release `reel/<id>` on `schemchuk/hivewood` (public) with `manifest.json`
   (`v: 2, kind: reel, id, release_at, ai: true`), `video.mp4`, `cover.png`, `post_de.txt`
   (the contract's file name; the text is Ukrainian), plus `video_ua.mp4` and `post_ua.txt`
   (the same video and text, for Facebook and Instagram; postpilot ADR 028, amended
   2026-12-01 at T17b). Checks before release as in factory
   ADR 011. Postpilot project `hivewood`: `approval = "auto"` (approval is done in our bot),
   `max_per_day = 2`.
5. The release id is the episode folder name; a second release of the same id is never made.

## Consequences
- Needs Volodymyr's OK for: the public repo, the postpilot project entry (a PR there), the
  channels (open question in `docs/02-architecture.md` section 6).
- Queue decisions are committed to `queue.yaml`. Rejection text may contain Volodymyr's own
  words, so it stays in the ignored local `work/queue-notes/`; the public queue stores only a
  reference to that note, never its text.
