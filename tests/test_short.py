"""The short version of a reel for YouTube (T100, spec F10)."""

import datetime as dt
import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import hivewood.bot
import hivewood.build
import hivewood.check
import hivewood.timing
import hivewood.voices
from hivewood import beats, builds, eleven, growth, release, short, timing, weekly
from hivewood import episode as episode_mod
from hivewood.bot import BotError, both_versions
from hivewood.build import StageError
from hivewood.check import Result
from hivewood.cycle import BERLIN, CycleError
from hivewood.telegram import video_shape
from hivewood.voices import Base, Voice, clip_key, reel_clips
from test_bot import EPISODE, OWNER, get_state, init_repo
from test_builds import NOON, Telegram, tap

REPO = Path(__file__).resolve().parent.parent


def episode(numbers):
    who = ["narrator", "opanas", "stepan", "odarka", "narrator"]
    return {"lines": [{"who": w, "ua": f"Рядок {n}."} for n, w in enumerate(who, 1)]} | (
        {} if numbers is None else {"short": numbers}
    )


@pytest.mark.parametrize("numbers", [None, [1, 2, 4, 5], [1, 2, 3, 4, 5]])
def test_a_whole_short_version_passes(numbers):
    assert short.problems(episode(numbers)) == []


@pytest.mark.parametrize(
    ("numbers", "why"),
    [
        ([], "line numbers from 1 to 5"),
        ("1-5", "line numbers from 1 to 5"),
        ([1, 3, 2, 5], "line numbers from 1 to 5"),
        ([1, 2, 2, 5], "line numbers from 1 to 5"),
        ([0, 2, 5], "line numbers from 1 to 5"),
        ([1, 2, 3, 6], "line numbers from 1 to 5"),
        ([1, True, 5], "line numbers from 1 to 5"),
        ([2, 3, 5], "the hook"),
        ([1, 2, 3], "the payoff"),
        ([1, 2, 5], "at least 2 lines of the heroes"),
    ],
)
def test_a_broken_one_is_named(numbers, why):
    assert why in " ".join(short.problems(episode(numbers)))


def test_flags_become_numbers():
    lines = [{"who": "a", "ua": "x", "short": True}, {"who": "b", "ua": "y", "short": False}]
    got = short.numbered({"title": "t", "lines": lines})
    assert got == {
        "title": "t",
        "short": [1],
        "lines": [{"who": "a", "ua": "x"}, {"who": "b", "ua": "y"}],
    }
    assert "short" not in short.numbered({"lines": [{"who": "a", "ua": "x"}]})


def test_reels_that_are_short_themselves_need_none():
    assert short.needed(62) and not short.needed(10)


# --- the short version as an episode of its own (T100b) ----------------------------------


def told(**change):
    lines = [
        {"who": "narrator", "ua": "Опанас рибалить."},
        {"who": "opanas", "ua": "Клює!", "enter": True},
        {"who": "stepan", "ua": "Та де."},
        {"who": "odarka", "ua": "А корова?", "enter": True},
        {"who": "narrator", "ua": "Так і рибалить."},
    ]
    base = {"id": "031-x", "date": dt.date(2026, 12, 28), "scene": "fence", "tempo": 1.05}
    return base | {"short": [1, 2, 3, 5], "lines": lines} | change


def test_the_short_version_is_an_episode_of_the_marked_lines():
    got = short.derive(told(new_place={"key": "mill"}, guest={"key": "petro"}))
    assert got["id"] == "031-x-short" and got["short_of"] == "031-x" and short.is_short(got)
    assert [ln["ua"] for ln in got["lines"]] == [
        "Опанас рибалить.",
        "Клює!",
        "Та де.",
        "Так і рибалить.",
    ]
    assert got["tempo"] == 1.05 and got["lines"][1]["enter"]  # same clips; one walks in, one waits
    assert not {"short", "new_place", "guest"} & set(got)
    assert episode_mod.ID_RE.match(got["id"])


def test_a_guest_who_speaks_in_it_stays_and_nobody_walks_in_step():
    got = short.derive(told(short=[1, 2, 4, 5], guest={"key": "odarka"}))
    assert got["guest"] == {"key": "odarka"}
    assert not any("enter" in ln for ln in got["lines"])  # both would come at once (T58)


def test_it_is_written_under_work_only_when_marked(tmp_path):
    folder = tmp_path / "episodes" / "031-x"
    folder.mkdir(parents=True)
    path = folder / "episode.yaml"
    path.write_text(yaml.safe_dump(told()), "utf-8")
    assert short.marked(path) and short.marked(folder)
    assert short.write(tmp_path, path) == tmp_path / "work/031-x-short/episode.yaml"
    plain = {k: v for k, v in told().items() if k != "short"}
    path.write_text(yaml.safe_dump(plain), "utf-8")
    assert not short.marked(path) and short.write(tmp_path, path) is None
    assert short.write(tmp_path, tmp_path / "none.yaml") is None


def test_its_own_tempo_outlives_the_release(tmp_path):
    """Its clips are voiced at the tempo `timing.fit` gave it, and Sunday looks for them."""
    folder = tmp_path / "episodes" / "031-x"
    folder.mkdir(parents=True)
    path = folder / "episode.yaml"
    path.write_text(yaml.safe_dump(told()), "utf-8")
    assert short.voiced_at(tmp_path, told())["tempo"] == 1.05  # not built: the long one's
    cut = short.write(tmp_path, path)
    cut.write_text(yaml.safe_dump(short.derive(told()) | {"tempo": 0.96}), "utf-8")
    assert short.built(tmp_path, path) == cut  # the release checks it and keeps it as it is
    assert short.voiced_at(tmp_path, told())["tempo"] == 0.96
    plain = {"id": "031-x", "tempo": 1.02, "lines": []}
    assert short.voiced_at(tmp_path, plain) == plain
    cut.unlink()
    assert short.built(tmp_path, path) == cut and cut.is_file()


def test_it_takes_the_long_versions_voice_clips(tmp_path):
    cut = short.derive(told())
    voices = {w: Voice(w, Base(w, presets=("p",))) for w in ("narrator", "opanas", "stepan")}
    long_dir = tmp_path / "work" / "031-x" / "voices"
    long_dir.mkdir(parents=True)
    names = []
    for i, line in enumerate(told()["lines"]):
        if line["who"] in voices:
            key = clip_key(line["ua"], voices[line["who"]], tmp_path)
            (long_dir / f"{i:02d}-{line['who']}-{key}.wav").write_bytes(line["ua"].encode())
            names.append(f"{line['who']}-{key}.wav")
    out = tmp_path / "work" / "031-x-short" / "voices"
    assert reel_clips(cut, voices, out, tmp_path) == [f"{i:02d}-{n}" for i, n in enumerate(names)]
    assert (out / f"03-{names[3]}").read_bytes() == "Так і рибалить.".encode()
    assert reel_clips(cut, voices, out, tmp_path) == []  # there already


def test_its_length_is_its_own():
    levers = growth.load(REPO)
    cut, reel = {"short_of": "031-x"}, {}
    assert timing.length_range(cut, levers) == (16.0, 26.0)
    assert timing.length_range(reel, levers) == (62.0, 86.0)
    assert timing.length_range({"format": "long"}, levers) == (240.0, 356.0)


def test_its_video_is_checked_at_20_to_30_seconds(tmp_path, monkeypatch):
    shutil.copyfile(REPO / "growth.yaml", tmp_path / "growth.yaml")
    seen = []
    monkeypatch.setattr(hivewood.check, "check", lambda v, c, length: seen.append(length) or [])
    for made in (short.derive(told()), told()):
        path = tmp_path / made["id"] / "episode.yaml"
        path.parent.mkdir()
        path.write_text(yaml.safe_dump(made), "utf-8")
        (tmp_path / "out" / made["id"]).mkdir(parents=True)
        (tmp_path / "out" / made["id"] / "video.mp4").write_bytes(b"v")
        hivewood.check.run(path, tmp_path)
    assert seen == [(20.0, 30.0), (62.0, 90.0)]


def test_the_director_hears_that_the_rest_is_left_out():
    assert "short version of a longer episode" in beats.task(short.derive(told()), {})
    assert "short version" not in beats.task(told(), {})


def test_it_plays_the_long_versions_music_for_no_credits(tmp_path):
    reel, cut = tmp_path / "031-x", tmp_path / "031-x-short"
    (reel / "generated/music").mkdir(parents=True)
    cut.mkdir()
    (reel / "generated/music/bed.wav").write_bytes(b"bed")
    side = {"credits": 979.0, "credits_measured": True}
    (reel / "generated/music/bed.gen.json").write_text(json.dumps(side), "utf-8")
    bed = {"id": "bed", "audio": "generated/music/bed.wav", "gain_db": -6.0}
    (reel / "assets.yaml").write_text(yaml.safe_dump({"music": [bed]}), "utf-8")
    mine = cut / "assets.yaml"
    mine.write_text(yaml.safe_dump({"contract": "assets/v1.3"}), "utf-8")
    assert eleven.share_music(reel, mine) is True
    doc = yaml.safe_load(mine.read_text("utf-8"))
    assert doc["music"] == [bed] and doc["contract"] == "assets/v1.4"
    assert (cut / bed["audio"]).read_bytes() == b"bed"
    copied = json.loads((cut / "generated/music/bed.gen.json").read_text("utf-8"))
    assert copied == {"credits": 0.0, "credits_measured": False}
    (reel / "assets.yaml").write_text("{}", "utf-8")
    assert eleven.share_music(reel, mine) is False
    assert eleven.share_music(tmp_path / "none", mine) is False


# --- both builds in the day's cycle ------------------------------------------------------


class Renderers:
    """`build.make` faked: a version in `broken` gets no video; `calls` keeps who was asked."""

    def __init__(self, root):
        self.root, self.broken, self.calls = root, set(), []

    def __call__(self, root, path, renderer):
        name = path.parent.name
        self.calls.append((name, renderer))
        if name in self.broken and renderer == "assembly":
            return None, StageError("director", "shot 3")
        video = self.root / "out" / name / "video.mp4"
        video.parent.mkdir(parents=True, exist_ok=True)
        video.write_bytes(b"new")
        return video, None


CUT = f"{EPISODE}-short"


@pytest.fixture
def day(tmp_path, monkeypatch):
    from hivewood.bot import BotController
    from hivewood.cycle import DailyCycle

    init_repo(tmp_path)
    (tmp_path / "out" / EPISODE / "video.mp4").unlink()
    path = tmp_path / "episodes" / EPISODE / "episode.yaml"
    data = yaml.safe_load(path.read_text("utf-8"))
    data |= {"lines": [{"who": "opanas", "ua": f"Стук {n}."} for n in range(4)], "short": [1, 3, 4]}
    path.write_text(yaml.safe_dump(data, allow_unicode=True), "utf-8")
    make = Renderers(tmp_path)
    monkeypatch.setattr(hivewood.build, "make", make)
    monkeypatch.setattr(hivewood.check, "run", lambda *a: [])
    monkeypatch.setattr(hivewood.timing, "fit", lambda *a: False)
    monkeypatch.setattr(hivewood.voices, "run_apart", lambda *a: 0)
    joined = tmp_path / "out" / EPISODE / "video.mp4"  # the faked videos cannot be joined
    monkeypatch.setattr(hivewood.bot, "both_versions", lambda *a: (joined, "🎬 Дві версії."))
    telegram = Telegram()
    bot = BotController(tmp_path, telegram, OWNER)
    return tmp_path, path, bot, DailyCycle(bot), telegram, make


def test_the_long_one_is_built_first_then_the_short_one(day):
    root, path, bot, cycle, telegram, make = day
    assert cycle._needs_build(path)
    assert cycle._build(path, NOON, "assembly") is True
    assert make.calls == [(EPISODE, "assembly"), (CUT, "assembly")]
    assert not cycle._needs_build(path)
    (root / "out" / CUT / "video.mp4").unlink()
    assert cycle._needs_build(path)


def test_only_the_missing_version_is_tried_again(day):
    root, path, bot, cycle, telegram, make = day
    make.broken = {CUT}
    assert cycle._build(path, NOON, "assembly") is False
    assert get_state(root)["state"] == "building" and telegram.videos == []
    assert "коротка версія, director: shot 3" in telegram.messages[-1][1]
    make.broken = set()
    cycle._builds(NOON + dt.timedelta(hours=1))
    assert make.calls == [(EPISODE, "assembly"), (CUT, "assembly"), (CUT, "assembly")]
    assert get_state(root)["state"] == "pending" and len(telegram.videos) == 1


def test_his_rebuild_makes_both_anew(day):
    root, path, bot, cycle, telegram, make = day
    cycle._build(path, NOON, "assembly")
    bot.preview(path)
    tap(bot, f"rebuild:{EPISODE}", get_state(root)["message_id"])
    assert builds.load(root, EPISODE).anew
    make.calls.clear()
    make.broken = {CUT}
    cycle._builds(NOON)
    assert make.calls == [(EPISODE, "assembly"), (CUT, "assembly")]
    assert not builds.load(root, EPISODE).anew
    cycle._builds(NOON + dt.timedelta(hours=1))
    assert make.calls[2:] == [(CUT, "assembly")]  # the new long one is kept


def test_a_video_that_fails_its_check_is_never_shown(day, monkeypatch):
    root, path, bot, cycle, telegram, make = day
    bad = [Result("duration", False, "31 s"), Result("container", True, "mp4")]
    monkeypatch.setattr(hivewood.check, "run", lambda p, root_: bad if p.parent.name == CUT else [])
    assert cycle._build(path, NOON, "assembly") is False
    assert not (root / "out" / CUT / "video.mp4").exists()
    assert (root / "out" / EPISODE / "video.mp4").exists()
    assert "output checks failed: duration" in telegram.messages[-1][1]
    assert get_state(root)["state"] == "building"


def test_a_video_whose_check_broke_is_not_kept(day, monkeypatch):
    root, path, bot, cycle, telegram, make = day

    def broken(path, root_):
        raise OSError("ffprobe")

    monkeypatch.setattr(hivewood.check, "run", broken)
    with pytest.raises(CycleError):
        cycle._build(path, NOON, "assembly")
    assert cycle._needs_build(path) and not (root / "out" / EPISODE / "video.mp4").exists()


def test_a_short_version_of_no_fitting_length_does_not_stop_the_day(day, monkeypatch):
    root, path, bot, cycle, telegram, make = day

    def fit(version, root_, voice):
        if version.parent.name == CUT:
            raise timing.LengthError(["episode lasts 12.0 s, need 16-26 s"])
        return False

    monkeypatch.setattr(hivewood.timing, "fit", fit)
    assert cycle._build(path, NOON, "assembly") is True
    assert make.calls == [(EPISODE, "assembly")]
    assert not short.marked(path) and not cycle._needs_build(path)
    assert "короткої версії не буде" in telegram.messages[-1][1]


def test_the_new_tempo_is_committed_before_the_render(day, monkeypatch):
    root, path, bot, cycle, telegram, make = day
    order = []
    monkeypatch.setattr(hivewood.timing, "fit", lambda version, *a: version == path)
    monkeypatch.setattr(cycle, "_commit", lambda paths, message: order.append(message))
    monkeypatch.setattr(hivewood.build, "make", lambda *a: order.append("make") or make(*a))
    assert cycle._build(path, NOON, "assembly") is True
    assert order == [f"tempo of {EPISODE}", "make", "make"]


def test_an_interrupted_rework_builds_both_anew(day):
    root, path, bot, cycle, telegram, make = day
    cycle._build(path, NOON, "assembly")
    bot.preview(path)
    bot.store.begin_rework(EPISODE)
    cycle._rejections(NOON)
    assert cycle._needs_build(path) and get_state(root)["state"] == "building"
    assert not (root / "out" / EPISODE / "video.mp4").exists()


# --- one preview, two releases (T100c) ---------------------------------------------------


def film(path, seconds, colour):
    """A small video of the shape the build gives both versions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    source = ["-f", "lavfi", "-i", f"color=c={colour}:s=108x192:r=30:d={seconds}"]
    source += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest"]
    done = ["-c:v", "libx264", "-c:a", "aac", str(path)]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *source, *done], check=True)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_one_preview_carries_both_versions(day, monkeypatch):
    root, path, bot, cycle, telegram, make = day
    monkeypatch.setattr(hivewood.bot, "both_versions", both_versions)
    film(root / "out" / CUT / "video.mp4", 2, "red")
    film(root / "out" / EPISODE / "video.mp4", 5, "blue")
    (root / "out" / CUT / "sounds.note.txt").write_text("крок", "utf-8")
    bot.preview(path)
    video, caption = telegram.videos[-1][1:3]
    assert len(telegram.videos) == 1 and video == root / "out" / EPISODE / "both.mp4"
    assert video_shape(video)[0]["duration"] == "7"
    assert "0:00 коротка, для YouTube.\n0:02 довга, для TikTok" in caption
    assert "Коротка версія: 🔇" in caption
    assert caption.endswith(f"Погоджуєш обидві версії ролика {EPISODE} до випуску?")
    before = video.stat().st_mtime_ns
    assert both_versions(root, EPISODE)[0].stat().st_mtime_ns == before  # not joined again
    (root / "out" / CUT / "video.mp4").unlink()
    with pytest.raises(BotError, match="has no video"):
        both_versions(root, EPISODE)


def test_the_weekly_note_reads_the_youtube_version(day):  # T100d
    root, path, bot, cycle, telegram, make = day
    for name, seconds in ((EPISODE, 78.0), (CUT, 23.5)):
        out = root / "out" / name
        out.mkdir(parents=True, exist_ok=True)
        (out / "timeline.json").write_text(json.dumps({"seconds": seconds}), "utf-8")
    report = SimpleNamespace(week=[{"title": "Тестовий епізод"}])
    episodes = weekly._episodes(root, dt.date(2026, 11, 30), dt.date(2026, 11, 30))
    assert weekly._match_channel_videos(report, episodes, root)[0]["seconds"] == 23.5


def test_his_one_yes_releases_both(day, monkeypatch):
    root, path, bot, cycle, telegram, make = day
    bot.store.ensure_pending(EPISODE)
    bot.store.approve(EPISODE)
    broken, made = {f"reel/{CUT}"}, []

    def prepare(path, root_, *, cut=False, **_):
        return SimpleNamespace(tag=f"reel/{CUT if cut else EPISODE}")

    def publish(plan):
        if plan.tag in made:
            raise release.AlreadyReleased("already exists")
        if plan.tag in broken:
            raise release.ReleaseError("creation failed")
        made.append(plan.tag)
        return plan.tag

    monkeypatch.setattr(release, "prepare", prepare)
    monkeypatch.setattr(release, "publish", publish)
    monkeypatch.setattr(release, "send_copy", lambda plan, root_: None)
    evening = dt.datetime.combine(dt.date(2026, 11, 30), dt.time(18, 5), BERLIN)
    cycle._release(evening, dt.time(18))
    half = get_state(root)
    assert half["state"] == "approved" and made == [half["release_tag"]] == [f"reel/{EPISODE}"]
    # no new long video may take the place of the one that is out
    assert "Уже випущено" in builds.button(bot, builds.REBUILD, EPISODE, None)
    broken.clear()
    cycle._release(evening, dt.time(18))
    cycle._release(evening, dt.time(18))
    item = get_state(root)
    assert made == [f"reel/{EPISODE}", f"reel/{CUT}"] and item["state"] == "released"
    assert (item["release_tag"], item["short_tag"]) == (f"reel/{EPISODE}", f"reel/{CUT}")
    assert "обидві версії передано" in telegram.messages[-1][1]
