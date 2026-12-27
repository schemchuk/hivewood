"""Prepare and publish an approved episode using postpilot's release contract (T17, T17b)."""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml

from hivewood import short
from hivewood.bot import QueueStore
from hivewood.check import CheckError, Result
from hivewood.check import run as check_episode
from hivewood.episode import ID_RE, episode_file, validate_path

REPOSITORY = "schemchuk/hivewood"
VIDEO_LABEL = "\n\nKI-generiertes Video / AI-generated video"
UA_VIDEO_LABEL = "\n\nВідео створено за допомогою ШІ / AI-generated video"
MAX_CAPTION_CHARS = 2200
MAX_CAPTION_BYTES = 12_000
MAX_UA_CAPTION_BYTES = 8_800
MAX_VIDEO_BYTES = 100_000_000
MAX_LONG_VIDEO_BYTES = 500_000_000  # postpilot T40: `"format": "long"`
MAX_COVER_BYTES = 10_000_000
MAX_TITLE_CHARS = 100  # YouTube, postpilot publishing contract `title_de.txt`
TAG_ID_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
Runner = Callable[..., subprocess.CompletedProcess[str]]
SEND_DIR = "HIVEWOOD_SEND_DIR"
# His folders in it, one per platform (T99, T102); Facebook takes the one of Instagram.
YOUTUBE_DIR, TIKTOK_DIR, INSTAGRAM_DIR = "YouTube", "TikTok", "Instagram"
RETRY_PAUSES = (10, 30)  # seconds before the 2nd and 3rd upload (T94)
# Who gets which version of an episode that has two (T100), by postpilot's logical names: it
# takes the project's own account of each.
SHORT_CHANNELS = ("youtube",)
LONG_CHANNELS = ("tiktok", "facebook", "instagram")
log = logging.getLogger("hivewood.release")


class ReleaseError(RuntimeError):
    """The episode cannot be released safely."""


class AlreadyReleased(ReleaseError):
    """The tag is out: nothing is published twice."""


class HalfReleased(ReleaseError):
    """One version of the pair is out (`tag`), the other failed and is still to come."""

    def __init__(self, tag: str, why: ReleaseError) -> None:
        self.tag = tag
        super().__init__(f"{tag} is out, the other version is not: {why}")


@dataclass(frozen=True)
class ReleasePlan:
    tag: str
    title: str
    manifest: bytes
    video: Path
    cover: Path
    post: bytes
    long: bool = False  # the Sunday episode (T68): a regular YouTube video, YouTube only
    channels: tuple[str, ...] = ()  # empty: every channel of the project


@dataclass(frozen=True)
class Handed:
    """One version of an episode that is out: by this run (`fresh`) or by an earlier one."""

    tag: str
    fresh: bool
    copy: Path | None = None  # in his send folder


def _release_time(value: str | None, now: dt.datetime) -> dt.datetime:
    if value is None:
        return (now + dt.timedelta(hours=1)).replace(microsecond=0)
    if "T" not in value:
        raise ReleaseError("release_at must use ISO 8601 with an uppercase T and UTC offset")
    try:
        parsed = dt.datetime.fromisoformat(value)
    except ValueError as exc:
        raise ReleaseError("release_at must be an ISO 8601 datetime with a UTC offset") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ReleaseError("release_at must include a UTC offset")
    current = now.astimezone(dt.UTC)
    release_at = parsed.astimezone(dt.UTC)
    if release_at < current - dt.timedelta(hours=1):
        raise ReleaseError("release_at cannot be more than one hour in the past")
    if release_at > current + dt.timedelta(days=60):
        raise ReleaseError("release_at cannot be more than 60 days ahead")
    return parsed.replace(microsecond=0)


def prepare(
    episode_path: Path,
    root: Path,
    *,
    release_at: str | None = None,
    now: dt.datetime | None = None,
    queue: QueueStore | None = None,
    check: Callable[[Path, Path], Sequence[Result]] = check_episode,
    cut: bool = False,
) -> ReleasePlan:
    """Validate an approved episode and describe its exact GitHub release assets. `cut`: those
    of its short version (T100), approved with the episode and told in its words."""
    root = root.resolve()
    episode_path = episode_path if episode_path.is_absolute() else root / episode_path
    episode_path = episode_path.resolve()
    try:
        episode_path.relative_to(root)
    except ValueError as exc:
        raise ReleaseError("episode must be inside the repository") from exc

    errors = validate_path(episode_path, root)
    if errors:
        raise ReleaseError("episode is not valid: " + "; ".join(errors))
    path = episode_file(episode_path)
    episode = yaml.safe_load(path.read_text(encoding="utf-8"))
    episode_id = episode.get("id")
    if (
        not isinstance(episode_id, str)
        or not ID_RE.fullmatch(episode_id)
        or not TAG_ID_RE.fullmatch(episode_id)
        or len(episode_id) > 80
    ):
        raise ReleaseError("episode id is not valid for a postpilot release tag")
    expected_path = root / "episodes" / episode_id / "episode.yaml"
    if path != expected_path:
        raise ReleaseError("episode folder name does not match its id")

    store = queue or QueueStore(root)
    try:
        item = store.get(episode_id)
    except (OSError, RuntimeError, ValueError, yaml.YAMLError) as exc:
        raise ReleaseError("could not read queue approval state") from exc
    if item is None or item.get("state") != "approved":
        raise ReleaseError(f"{episode_id}: approve it in Telegram before release")

    two, version, name = bool(episode.get(short.KEY)), episode_path, episode_id
    if cut:
        made = short.built(root, path)
        if made is None:
            raise ReleaseError(f"{episode_id}: no short version is marked in it")
        version, name = made, short.version_id(episode_id)
    output = root / "out" / name
    video, cover = output / "video.mp4", output / "cover.png"
    long = episode.get("format") == "long"
    limit = MAX_LONG_VIDEO_BYTES if long else MAX_VIDEO_BYTES
    if not video.is_file():
        raise ReleaseError(f"{video}: render the episode before release")
    if video.stat().st_size > limit:
        raise ReleaseError(f"{video}: exceeds the {limit:,}-byte limit")
    try:
        results = check(version, root)
    except (CheckError, OSError, ValueError) as exc:
        raise ReleaseError(f"video check failed: {exc}") from exc
    failures = [result for result in results if not result.ok]
    if failures:
        details = "; ".join(f"{result.name}: {result.detail}" for result in failures)
        raise ReleaseError("video check failed: " + details)
    if not cover.is_file() or cover.stat().st_size > MAX_COVER_BYTES:
        raise ReleaseError(f"{cover}: missing or larger than {MAX_COVER_BYTES:,} bytes")

    post = episode.get("post")
    if not isinstance(post, str) or not post.strip() or "\0" in post:
        raise ReleaseError("episode post must be non-empty UTF-8 text without NUL characters")
    if long:  # chapters at each moment, from the voiced timeline (T68)
        from hivewood import sunday

        timeline = output / "timeline.json"
        if timeline.is_file():
            marks = sunday.chapters(episode, json.loads(timeline.read_text(encoding="utf-8")))
            if marks:
                post = f"{post.rstrip()}\n\n{marks}"
    post_bytes = post.encode("utf-8")
    if len(post_bytes) > MAX_CAPTION_BYTES:
        raise ReleaseError(f"post_de.txt exceeds {MAX_CAPTION_BYTES:,} bytes")
    if len(post + VIDEO_LABEL) > MAX_CAPTION_CHARS:
        raise ReleaseError(f"post plus the AI video label exceeds {MAX_CAPTION_CHARS} characters")
    # Facebook and Instagram take the same Ukrainian text as post_ua.txt (postpilot ADR 028).
    if len(post_bytes) > MAX_UA_CAPTION_BYTES:
        raise ReleaseError(f"post_ua.txt exceeds {MAX_UA_CAPTION_BYTES:,} bytes")
    if len(post + UA_VIDEO_LABEL) > MAX_CAPTION_CHARS:
        raise ReleaseError(
            f"post plus the Ukrainian AI video label exceeds {MAX_CAPTION_CHARS} characters"
        )

    now = now or dt.datetime.now(dt.UTC)
    scheduled = _release_time(release_at, now)
    manifest = {
        "v": 2,
        "kind": "reel",
        "id": name,
        "release_at": scheduled.isoformat(timespec="seconds"),
        "ai": True,
    }
    if long:
        manifest["format"] = "long"
    channels = (SHORT_CHANNELS if cut else LONG_CHANNELS) if two else ()
    if channels:
        manifest["channels"] = list(channels)
    title = episode.get("title")
    if not isinstance(title, str) or not title.strip() or "\0" in title:
        title = episode_id
    return ReleasePlan(
        tag=f"reel/{name}",
        title=title,
        manifest=json.dumps(manifest, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
        video=video,
        cover=cover,
        post=post_bytes,
        long=long,
        channels=channels,
    )


def _gh(runner: Runner, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return runner(
            ["gh", "release", *args, "--repo", REPOSITORY],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise ReleaseError(f"GitHub CLI could not start ({type(exc).__name__})") from None


def log_failure(command: str, tag: str, done: subprocess.CompletedProcess[str]) -> None:
    error = (done.stderr or "").strip()[-1000:]
    log.warning("gh release %s %s failed (exit %s): %s", command, tag, done.returncode, error)


def _published(tag: str, runner: Runner) -> bool:
    """Whether the release is out. A draft an interrupted upload left is deleted: postpilot
    never sees a draft, so it must not count as published (T94)."""
    view = _gh(runner, "view", tag, "--json", "isDraft", "--jq", ".isDraft")
    if view.returncode != 0:
        return False
    if view.stdout.strip() != "true":
        return True
    log.warning("%s: deleting the draft of an unfinished upload", tag)
    delete = _gh(runner, "delete", tag, "--yes")
    if delete.returncode != 0:
        log_failure("delete", tag, delete)
        raise ReleaseError(f"could not delete the unfinished draft of {tag}")
    return False


def publish(
    plan: ReleasePlan,
    *,
    runner: Runner = subprocess.run,
    sleep: Callable[[float], None] = time.sleep,
) -> str:
    """Create one regular GitHub release; an existing tag is an idempotent refusal."""
    if _published(plan.tag, runner):
        raise AlreadyReleased(f"release {plan.tag} already exists; refusing to publish twice")

    with tempfile.TemporaryDirectory(prefix="hivewood-release-") as temp_name:
        assets = Path(temp_name)
        (assets / "manifest.json").write_bytes(plan.manifest)
        shutil.copyfile(plan.video, assets / "video.mp4")
        shutil.copyfile(plan.cover, assets / "cover.png")
        (assets / "post_de.txt").write_bytes(plan.post)
        # The Ukrainian pair: same video, same text (postpilot ADR 028). Every account of the
        # project publishes in Ukrainian, so without it nobody takes even a long video.
        shutil.copyfile(plan.video, assets / "video_ua.mp4")
        (assets / "post_ua.txt").write_bytes(plan.post)
        # YouTube's title is the episode's title, not postpilot's dated default (T61).
        title = plan.title.strip()
        extra: list[str] = []
        if title and title != plan.tag.partition("/")[2] and len(title) <= MAX_TITLE_CHARS:
            (assets / "title_de.txt").write_text(title, encoding="utf-8")
            extra.append(str(assets / "title_de.txt"))
        command = [
            "create",
            plan.tag,
            str(assets / "manifest.json"),
            str(assets / "video.mp4"),
            str(assets / "cover.png"),
            str(assets / "post_de.txt"),
            str(assets / "video_ua.mp4"),
            str(assets / "post_ua.txt"),
            *extra,
            "--title",
            plan.title,
            "--notes",
            f"Hivewood reel {plan.tag.partition('/')[2]}.",
        ]
        for pause in (*RETRY_PAUSES, None):
            create = _gh(runner, *command)
            if create.returncode == 0:
                return plan.tag
            log_failure("create", plan.tag, create)
            if pause is not None:
                sleep(pause)
            # The upload may have gone through although gh reported a failure.
            if _published(plan.tag, runner):
                return plan.tag
    raise ReleaseError(
        f"GitHub release creation failed (gh exit {create.returncode}); "
        "the gh error is in the journal"
    )


def hand_over(
    episode_path: Path,
    root: Path,
    *,
    release_at: str | None = None,
    now: dt.datetime | None = None,
    queue: QueueStore | None = None,
) -> list[Handed]:
    """Release every version of the episode: the one it always had, then its short one (T100).

    Both are checked before either goes out. One that is out already is left alone and one
    that fails does not hold the other, so a rerun finishes a half-done pair."""
    plans = [prepare(episode_path, root, release_at=release_at, now=now, queue=queue)]
    if short.marked(root / episode_path):
        plans.append(
            prepare(episode_path, root, release_at=release_at, now=now, queue=queue, cut=True)
        )
    out: list[Handed] = []
    failed: ReleaseError | None = None
    for plan in plans:
        try:
            tag = publish(plan)
        except AlreadyReleased:
            out.append(Handed(plan.tag, fresh=False))
        except ReleaseError as exc:
            failed = failed or exc
        else:
            out.append(Handed(tag, fresh=True, copy=send_copy(plan, root)))
    if failed and out:
        raise HalfReleased(out[0].tag, failed)
    if failed:
        raise failed
    return out


def _send_dir(root: Path) -> Path | None:
    value = os.environ.get(SEND_DIR, "")
    env = root / ".env"
    if not value and env.is_file():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, sep, rest = line.strip().partition("=")
            if sep and name.strip() == SEND_DIR:
                value = rest.strip().strip("\"'")
    return Path(value).expanduser() if value else None


def send_copy(plan: ReleasePlan, root: Path) -> Path | None:
    """Copy the video of a fresh release into his send folder, a folder of each platform
    (T102): of two versions the short one lies in `YouTube/`, the long one in `TikTok/` and
    `Instagram/` (T100). A long episode goes to YouTube only.

    The folder is a machine setting (`HIVEWOOD_SEND_DIR`, environment or .env); unset means
    no copy. A failed copy is logged and never stops the release. Returns the first copy.
    """
    try:
        folder = _send_dir(root)
        if folder is None:
            return None
        episode_id = plan.tag.partition("/")[2]
        title = re.sub(r"[/\\\0]", " ", plan.title).strip()
        name = episode_id if title in ("", episode_id) else f"{episode_id} {title}"
        platforms = []
        if plan.channels != LONG_CHANNELS:
            platforms.append(YOUTUBE_DIR)
        if not plan.long and plan.channels != SHORT_CHANNELS:
            platforms += [TIKTOK_DIR, INSTAGRAM_DIR]
        targets = [folder / platform / f"{name}.mp4" for platform in platforms]
        for target in targets:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(plan.video, target)
    except OSError as exc:
        log.warning("send copy of %s failed: %s", plan.tag, exc)
        return None
    return targets[0]
