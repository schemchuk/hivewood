import datetime as dt
import json
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from hivewood import release
from hivewood.check import Result
from hivewood.cli import main
from hivewood.release import ReleaseError, ReleasePlan, prepare, publish


class ApprovedQueue:
    def __init__(self, state="approved"):
        self.state = state

    def get(self, episode_id):
        return {"episode": episode_id, "state": self.state} if self.state else None


def release_repo(root: Path) -> Path:
    (root / "characters").mkdir()
    (root / "scenes").mkdir()
    episode_dir = root / "episodes" / "001-test"
    episode_dir.mkdir(parents=True)
    output = root / "out" / "001-test"
    output.mkdir(parents=True)
    (root / "characters" / "cast.yaml").write_text(
        "poses: [idle, talking]\nheroes:\n  opanas:\n    name: Опанас\n", "utf-8"
    )
    (root / "scenes" / "scenes.yaml").write_text("scenes:\n  fence: тин\n", "utf-8")
    (episode_dir / "episode.yaml").write_text(
        """id: 001-test
title: Test reel
date: 2026-11-30
source: fixture
scene: fence
political: false
hook: Опанас виходить до тину.
loop: Він повертається до тину.
post: Короткий підпис.
lines:
  - who: opanas
    ua: Добрий день.
""",
        "utf-8",
    )
    (output / "video.mp4").write_bytes(b"video")
    (output / "cover.png").write_bytes(b"cover")
    return episode_dir


def pass_check(_episode: Path, _root: Path):
    return [Result("video", True, "ok")]


def test_prepare_builds_v2_manifest_for_approved_episode(tmp_path):
    episode = release_repo(tmp_path)
    now = dt.datetime(2026, 11, 30, 12, tzinfo=dt.UTC)
    plan = prepare(
        episode,
        tmp_path,
        now=now,
        queue=ApprovedQueue(),
        check=pass_check,
    )

    assert plan.tag == "reel/001-test"
    assert plan.video == tmp_path / "out" / "001-test" / "video.mp4"
    assert plan.cover == tmp_path / "out" / "001-test" / "cover.png"
    assert plan.post == "Короткий підпис.".encode()
    assert json.loads(plan.manifest) == {
        "v": 2,
        "kind": "reel",
        "id": "001-test",
        "release_at": "2026-11-30T13:00:00+00:00",
        "ai": True,
    }


def test_prepare_requires_telegram_approval(tmp_path):
    episode = release_repo(tmp_path)
    with pytest.raises(ReleaseError, match="approve it in Telegram"):
        prepare(episode, tmp_path, queue=ApprovedQueue(None), check=pass_check)


def test_release_at_requires_an_offset_and_contract_window(tmp_path):
    episode = release_repo(tmp_path)
    now = dt.datetime(2026, 11, 30, 12, tzinfo=dt.UTC)
    with pytest.raises(ReleaseError, match="UTC offset"):
        prepare(
            episode,
            tmp_path,
            release_at="2026-11-30T13:00:00",
            now=now,
            queue=ApprovedQueue(),
            check=pass_check,
        )
    with pytest.raises(ReleaseError, match="60 days"):
        prepare(
            episode,
            tmp_path,
            release_at="2027-02-01T12:00:00+00:00",
            now=now,
            queue=ApprovedQueue(),
            check=pass_check,
        )


def test_prepare_checks_the_ukrainian_caption_limit(tmp_path):
    episode = release_repo(tmp_path)
    path = episode / "episode.yaml"
    # Fits with the German label but not with the longer Ukrainian one.
    post = "а" * (release.MAX_CAPTION_CHARS - len(release.VIDEO_LABEL))
    text = path.read_text("utf-8").replace("post: Короткий підпис.", f"post: {post}")
    path.write_text(text, "utf-8")
    with pytest.raises(ReleaseError, match="Ukrainian AI video label"):
        prepare(episode, tmp_path, queue=ApprovedQueue(), check=pass_check)


def test_publish_uploads_only_contract_assets(tmp_path):
    video = tmp_path / "video.mp4"
    cover = tmp_path / "cover.png"
    video.write_bytes(b"video")
    cover.write_bytes(b"cover")
    plan = ReleasePlan("reel/001-test", "Test reel", b'{"v":2}', video, cover, b"Caption")
    calls = []

    def runner(command, **kwargs):
        calls.append(command)
        if command[2] == "view":
            return subprocess.CompletedProcess(command, 1, "", "not found")
        assets = [Path(part) for part in command if Path(part).is_file()]
        assert {asset.name for asset in assets} == {
            "manifest.json",
            "video.mp4",
            "cover.png",
            "post_de.txt",
            "video_ua.mp4",
            "post_ua.txt",
            "title_de.txt",
        }
        by_name = {asset.name: asset for asset in assets}
        assert by_name["title_de.txt"].read_text("utf-8") == "Test reel"
        assert by_name["post_de.txt"].read_bytes() == b"Caption"
        assert by_name["post_ua.txt"].read_bytes() == b"Caption"
        assert by_name["video_ua.mp4"].read_bytes() == b"video"
        return subprocess.CompletedProcess(command, 0, "", "")

    assert publish(plan, runner=runner) == "reel/001-test"
    assert [call[2] for call in calls] == ["view", "create"]


@pytest.mark.parametrize("title", ["001-test", "т" * 101, "  "])
def test_publish_leaves_out_a_title_youtube_cannot_take(tmp_path, title):
    """T61: no title file for the id fallback or an over-long title; postpilot decides then."""
    video = tmp_path / "video.mp4"
    cover = tmp_path / "cover.png"
    video.write_bytes(b"video")
    cover.write_bytes(b"cover")
    plan = ReleasePlan("reel/001-test", title, b'{"v":2}', video, cover, b"Caption")

    def runner(command, **kwargs):
        if command[2] == "view":
            return subprocess.CompletedProcess(command, 1, "", "not found")
        assert "title_de.txt" not in {Path(part).name for part in command if Path(part).is_file()}
        return subprocess.CompletedProcess(command, 0, "", "")

    assert publish(plan, runner=runner) == "reel/001-test"


def test_publish_refuses_existing_release(tmp_path):
    video = tmp_path / "video.mp4"
    cover = tmp_path / "cover.png"
    video.write_bytes(b"video")
    cover.write_bytes(b"cover")
    plan = ReleasePlan("reel/001-test", "Test reel", b'{"v":2}', video, cover, b"Caption")
    calls = []

    def runner(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, "existing", "")

    with pytest.raises(ReleaseError, match="refusing to publish twice"):
        publish(plan, runner=runner)
    assert len(calls) == 1


def test_cli_requires_confirmation_before_publication(monkeypatch, capsys):
    def unexpected_prepare(*args, **kwargs):
        raise AssertionError("preparation must not run before the publication confirmation")

    monkeypatch.setattr(release, "prepare", unexpected_prepare)
    assert main(["release", "episodes/001-test"]) == 1
    assert "requires --confirm" in capsys.readouterr().err


def test_cli_publishes_only_after_confirmation(monkeypatch, capsys, tmp_path):
    plan = ReleasePlan("reel/001-test", "Test", b"{}", tmp_path / "v", tmp_path / "c", b"x")
    monkeypatch.setattr(release, "prepare", lambda *args, **kwargs: plan)
    monkeypatch.setattr(release, "publish", lambda prepared: prepared.tag)
    monkeypatch.setattr(release, "send_copy", lambda prepared, root: tmp_path / "fb.mp4")
    assert main(["release", "episodes/001-test", "--confirm"]) == 0
    out = capsys.readouterr().out
    assert "created GitHub release reel/001-test" in out
    assert f"copied to {tmp_path / 'fb.mp4'}" in out


def send_plan(tmp_path: Path, title: str = "Пенальті на педалях") -> ReleasePlan:
    video = tmp_path / "video.mp4"
    video.write_bytes(b"video")
    return ReleasePlan(
        tag="reel/002-20261201",
        title=title,
        manifest=b"{}",
        video=video,
        cover=tmp_path / "cover.png",
        post=b"post",
    )


def test_send_copy_fills_his_folder_and_one_of_each_platform(tmp_path, monkeypatch):
    folder = tmp_path / "send"
    monkeypatch.setenv(release.SEND_DIR, str(folder))
    name = "002-20261201 Пенальті на педалях"
    assert release.send_copy(send_plan(tmp_path), tmp_path) == folder / "YouTube" / f"{name}.mp4"
    files = {p.relative_to(folder).as_posix() for p in folder.rglob("*.mp4")}
    assert files == {
        f"{name} - Facebook, Instagram.mp4",
        f"YouTube/{name}.mp4",
        f"TikTok/{name}.mp4",
    }
    assert all((folder / f).read_bytes() == b"video" for f in files)


def test_send_copy_of_a_long_episode_goes_to_youtube_only(tmp_path, monkeypatch):
    folder = tmp_path / "send"
    monkeypatch.setenv(release.SEND_DIR, str(folder))
    plan = replace(send_plan(tmp_path), long=True)
    copy = release.send_copy(plan, tmp_path)
    assert list(folder.rglob("*.mp4")) == [copy] and copy.parent.name == "YouTube"


def test_send_copy_reads_the_folder_from_dotenv(tmp_path, monkeypatch):
    monkeypatch.delenv(release.SEND_DIR, raising=False)
    (tmp_path / ".env").write_text(f'{release.SEND_DIR}="{tmp_path / "send"}"\n', "utf-8")
    copy = release.send_copy(send_plan(tmp_path, "a/b"), tmp_path)
    assert copy is not None and copy.name == "002-20261201 a b.mp4"


def test_send_copy_without_a_folder_does_nothing(tmp_path, monkeypatch):
    monkeypatch.delenv(release.SEND_DIR, raising=False)
    assert release.send_copy(send_plan(tmp_path), tmp_path) is None


def test_a_failed_send_copy_is_logged_not_raised(tmp_path, monkeypatch, caplog):
    blocker = tmp_path / "file"
    blocker.write_text("x", "utf-8")
    monkeypatch.setenv(release.SEND_DIR, str(blocker / "send"))
    assert release.send_copy(send_plan(tmp_path), tmp_path) is None
    assert "send copy of reel/002-20261201 failed" in caplog.text


def test_send_copy_puts_each_version_where_it_went(tmp_path, monkeypatch):  # T100
    folder = tmp_path / "send"
    monkeypatch.setenv(release.SEND_DIR, str(folder))
    long = replace(send_plan(tmp_path, "Т"), channels=release.LONG_CHANNELS)
    cut = replace(long, tag=f"{long.tag}-short", channels=release.SHORT_CHANNELS)
    release.send_copy(long, tmp_path)
    release.send_copy(cut, tmp_path)
    assert {p.relative_to(folder).as_posix() for p in folder.rglob("*.mp4")} == {
        "YouTube/002-20261201-short Т.mp4",
        "TikTok/002-20261201 Т.mp4",
        "002-20261201 Т - Facebook, Instagram.mp4",
    }


# --- two versions, two releases (T100) ---------------------------------------------------


def pair_repo(root: Path) -> Path:
    episode = release_repo(root)
    path = episode / "episode.yaml"
    text = path.read_text("utf-8").split("lines:")[0] + "lines:\n"
    text += "".join(f"  - {{who: opanas, ua: Рядок {n}.}}\n" for n in range(1, 5))
    path.write_text(text + "short: [1, 2, 4]\n", "utf-8")
    cut = root / "out" / "001-test-short"
    cut.mkdir()
    (cut / "video.mp4").write_bytes(b"short video")
    (cut / "cover.png").write_bytes(b"short cover")
    return episode


def test_each_version_carries_its_own_channels(tmp_path):
    episode, checked = pair_repo(tmp_path), []

    def check(path, root):
        checked.append(path.parent.name if path.name == "episode.yaml" else path.name)
        return pass_check(path, root)

    long, cut = (
        prepare(episode, tmp_path, queue=ApprovedQueue(), check=check, cut=cut)
        for cut in (False, True)
    )
    assert (long.tag, cut.tag) == ("reel/001-test", "reel/001-test-short")
    assert json.loads(long.manifest)["channels"] == ["tiktok", "facebook", "instagram"]
    assert json.loads(cut.manifest)["channels"] == ["youtube"]
    assert json.loads(cut.manifest)["id"] == "001-test-short"
    assert cut.video.read_bytes() == b"short video" and cut.cover.read_bytes() == b"short cover"
    assert (cut.title, cut.post) == (long.title, long.post)  # one story, no new words
    assert checked == ["001-test", "001-test-short"]


def test_an_episode_without_a_short_version_has_none_to_release(tmp_path):
    episode = release_repo(tmp_path)
    with pytest.raises(ReleaseError, match="no short version"):
        prepare(episode, tmp_path, queue=ApprovedQueue(), check=pass_check, cut=True)


class Hub:
    """GitHub in memory: `publish` faked, the tags in `broken` fail."""

    def __init__(self, monkeypatch, *broken):
        self.out, self.broken, self.made = set(), set(broken), []
        real = prepare
        monkeypatch.setattr(
            release, "prepare", lambda *a, **k: real(*a, **{**k, "check": pass_check})
        )
        monkeypatch.setattr(release, "publish", self.publish)
        monkeypatch.setattr(release, "send_copy", lambda plan, root: None)

    def publish(self, plan):
        if plan.tag in self.out:
            raise release.AlreadyReleased(f"release {plan.tag} already exists")
        if plan.tag in self.broken:
            raise ReleaseError("GitHub release creation failed")
        self.out.add(plan.tag)
        self.made.append(plan.tag)
        return plan.tag


@pytest.mark.parametrize("broken", ["reel/001-test", "reel/001-test-short"])
def test_a_half_done_pair_is_finished_not_repeated(tmp_path, monkeypatch, broken):
    episode, hub = pair_repo(tmp_path), Hub(monkeypatch, broken)
    with pytest.raises(release.HalfReleased, match="creation failed") as half:
        release.hand_over(episode, tmp_path, queue=ApprovedQueue())
    assert hub.made == [half.value.tag]
    assert len(hub.made) == 1 and broken not in hub.made  # one broken never holds the other
    hub.broken.clear()
    out = release.hand_over(episode, tmp_path, queue=ApprovedQueue())
    assert [version.tag for version in out] == ["reel/001-test", "reel/001-test-short"]
    assert [version.tag for version in out if version.fresh] == [broken]
    assert sorted(hub.made) == ["reel/001-test", "reel/001-test-short"]


def test_nothing_goes_out_while_one_version_is_not_ready(tmp_path, monkeypatch):
    episode, hub = pair_repo(tmp_path), Hub(monkeypatch)
    (tmp_path / "out" / "001-test-short" / "video.mp4").unlink()
    with pytest.raises(ReleaseError, match="render the episode"):
        release.hand_over(episode, tmp_path, queue=ApprovedQueue())
    assert hub.made == []


def test_cli_refuses_a_pair_that_is_out(tmp_path, monkeypatch, capsys):
    pair_repo(tmp_path)
    hub = Hub(monkeypatch)
    monkeypatch.setattr(release, "QueueStore", lambda root: ApprovedQueue())
    command = ["release", "episodes/001-test", "--confirm", "--root", str(tmp_path)]
    assert main(command) == 0
    assert capsys.readouterr().out.count("created GitHub release") == 2
    assert main(command) == 1
    assert "refusing to publish twice" in capsys.readouterr().err and len(hub.made) == 2


class Gh:
    """A fake `gh`: `creates` are the exit codes in turn, `draft` what `view` finds."""

    def __init__(self, creates, draft=None):
        self.creates, self.draft, self.calls = list(creates), draft, []

    def __call__(self, command, **kwargs):
        self.calls.append(command[2])
        if command[2] == "view":
            found = self.draft is not None
            return subprocess.CompletedProcess(command, 0 if found else 1, self.draft or "", "")
        if command[2] == "delete":
            self.draft = None
            return subprocess.CompletedProcess(command, 0, "", "")
        return subprocess.CompletedProcess(command, self.creates.pop(0), "", "upload broke")


def test_publish_tries_the_upload_again_and_keeps_the_error(tmp_path, caplog):
    gh, pauses = Gh([1, 0]), []
    plan = send_plan(tmp_path)
    plan.cover.write_bytes(b"cover")

    assert publish(plan, runner=gh, sleep=pauses.append) == plan.tag
    assert gh.calls == ["view", "create", "view", "create"]
    assert pauses == [release.RETRY_PAUSES[0]]
    assert "upload broke" in caplog.text


def test_publish_gives_up_after_three_uploads(tmp_path):
    gh = Gh([1, 1, 1])
    plan = send_plan(tmp_path)
    plan.cover.write_bytes(b"cover")

    with pytest.raises(ReleaseError, match="creation failed"):
        publish(plan, runner=gh, sleep=lambda seconds: None)
    assert gh.calls.count("create") == 3


def test_publish_replaces_the_draft_of_an_unfinished_upload(tmp_path):
    gh = Gh([0], draft="true\n")
    plan = send_plan(tmp_path)
    plan.cover.write_bytes(b"cover")

    assert publish(plan, runner=gh) == plan.tag
    assert gh.calls == ["view", "delete", "create"]
