import datetime as dt
import json
import subprocess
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
        }
        by_name = {asset.name: asset for asset in assets}
        assert by_name["post_de.txt"].read_bytes() == b"Caption"
        assert by_name["post_ua.txt"].read_bytes() == b"Caption"
        assert by_name["video_ua.mp4"].read_bytes() == b"video"
        return subprocess.CompletedProcess(command, 0, "", "")

    assert publish(plan, runner=runner) == "reel/001-test"
    assert [call[2] for call in calls] == ["view", "create"]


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
    assert main(["release", "episodes/001-test", "--confirm"]) == 0
    assert "created GitHub release reel/001-test" in capsys.readouterr().out
