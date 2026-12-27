# ruff: noqa: F811 - pytest fixtures imported from test_writers
"""The Sunday episode (T68, spec F19): the week's whole story in 4-6 minutes."""

import datetime as dt
import json
import shutil
import subprocess
from dataclasses import replace

import pytest
import yaml

from hivewood import beats, build, release, sunday, week
from hivewood.check import run as check
from hivewood.cycle import BERLIN, DailyCycle
from test_auto_rework import Bot, StoreWithGet
from test_week import MONDAY
from test_week import stored_plan as t67_plan
from test_writers import Fake, brain, data, root  # noqa: F401 - fixtures

SATURDAY = MONDAY + dt.timedelta(days=5)
SUNDAY = MONDAY + dt.timedelta(days=6)
REELS = {
    1: ["hryts", "odarka", "chort", "hnidko"],
    2: ["hryts", "odarka", "chort"],
    4: ["hryts", "odarka", "opanas"],
}
STATES = {"001-20261221": "released", "002-20261222": "released", "004-20261224": "released"}
STATES |= {"003-20261223": "dropped"}  # moment 3 left the plan
WORDS = "Та воно ж так і було, ніхто не бачив, а всі знають, хто дзвін виніс уночі"  # 77 chars


def stored_plan():
    return t67_plan() | {"week": "2026-W52", "monday": MONDAY}


def reel_lines(n, who):
    return [{"who": w, "ua": f"Момент {n}, каже {w}.", "action": "talking"} for w in who]


def setup_week(root):
    (root / "episodes").mkdir(exist_ok=True)
    week.save(root, stored_plan())
    for n, who in [*REELS.items(), (3, ["odarka", "opanas"])]:
        ep_id = f"00{n}-{MONDAY + dt.timedelta(days=n - 1):%Y%m%d}"
        episode = {
            "id": ep_id,
            "title": f"Ролик {n}",
            "date": MONDAY + dt.timedelta(days=n - 1),
            "source": "research#x",
            "week": "2026-W52",
            "moment": n,
            "political": "chort" in who,
            "scene": "fence",
            "hook": "гак",
            "loop": "петля",
            "post": "допис",
            "lines": reel_lines(n, who),
        }
        episode["lines"][0]["enter"] = True
        path = root / "episodes" / ep_id / "episode.yaml"
        path.parent.mkdir(parents=True)
        path.write_text(yaml.safe_dump(episode, allow_unicode=True), "utf-8")
        out = root / "out" / ep_id
        out.mkdir(parents=True)
        (out / "timeline.json").write_text(json.dumps({"seconds": 20.0}), "utf-8")


def new(who, count, first=None):
    lines = [{"who": w, "ua": WORDS, "action": "talking"} for w in who * count]
    if first:
        lines[0] = {"who": who[0], "ua": first, "action": "talking"}
    return lines


def answer(count=8, **change):
    """Three reels of 20 s and 4 new parts of `count` lines of 77 characters (~7 s each)."""
    who = ["odarka", "hryts"]
    parts = [
        {"kind": "opening", "title": "Дзвона нема", "what": "питання", "scene": "fence",
         "lines": new(who, count // 2)},
        {"kind": "moment", "moment": 1, "title": "Хто бачив", "scene": "fence"},
        {"kind": "bridge", "title": "Уночі", "what": "чому", "scene": "well",
         "lines": new(who, count // 2)},
        {"kind": "moment", "moment": 2, "title": "Чорт клянеться", "scene": "fence"},
        {"kind": "bridge", "title": "Гриць знає", "what": "секрет", "scene": "tavern",
         "lines": new(who, count // 2)},
        {"kind": "moment", "moment": 4, "title": "Опанас", "scene": "fence"},
        {"kind": "finale", "title": "Дзвін знайшовся", "what": "відповідь", "scene": "fence",
         "lines": new(who, count // 2)},
    ]  # fmt: skip
    base = {
        "title": "Хто вкрав дзвін",
        "hook": "Дзвіниця порожня.",
        "loop": "Дзвін знову на місці.",
        "post": "Цілий тиждень Плітківці шукали дзвін.",
        "parts": parts,
    }
    return base | change


def write(root, data, *answers):
    b, fake = brain(root, data, *answers)
    return sunday.write(b, SATURDAY, STATES), fake


def test_the_long_script_keeps_every_released_line_in_order(root, data):
    setup_week(root)
    path, fake = write(root, data, answer())
    episode = yaml.safe_load(path.read_text("utf-8"))
    assert path.parent.name == "005-20261227" and episode["date"] == SUNDAY
    assert episode["format"] == "long" and episode["week"] == "2026-W52"
    kinds = [p["kind"] for p, _ in sunday.parts(episode)]
    assert kinds == ["opening", "moment", "bridge", "moment", "bridge", "moment", "finale"]
    for part, lines in sunday.parts(episode):
        if part["kind"] == "moment":
            want = reel_lines(part["moment"], REELS[part["moment"]])
            assert lines == want  # verbatim, the enter mark left to the reel's own plan
            assert part["reel"].startswith(f"00{part['moment']}-")
    assert 255 <= episode["estimate_s"] <= 330
    assert "Момент 3, каже" not in fake.stdins[0]  # the dropped reel is told around
    assert "Ролик 4" in fake.stdins[0] and "Хто вкрав дзвін" in fake.stdins[0]


def setup_long_week(root):
    """Six reels of 78 s, each with a short version of 21 s (T100)."""
    (root / "episodes").mkdir(exist_ok=True)
    week.save(root, stored_plan())
    states = {}
    for n in range(1, 7):
        day = MONDAY + dt.timedelta(days=n - 1)
        ep_id = f"00{n}-{day:%Y%m%d}"
        lines = [
            {"who": ["odarka", "opanas"][i % 2], "ua": f"Ролик {n}, рядок {i + 1}."}
            for i in range(20)
        ]
        episode = {"id": ep_id, "title": f"Ролик {n}", "date": day, "week": "2026-W52"}
        episode |= {"moment": n, "scene": "fence", "tempo": 1.05, "short": [1, 2, 5, 20]}
        path = root / "episodes" / ep_id / "episode.yaml"
        path.parent.mkdir(parents=True)
        path.write_text(yaml.safe_dump(episode | {"lines": lines}, allow_unicode=True), "utf-8")
        for name, seconds in ((ep_id, 78.0), (f"{ep_id}-short", 21.0)):
            (root / "out" / name).mkdir(parents=True)
            timeline = root / "out" / name / "timeline.json"
            timeline.write_text(json.dumps({"seconds": seconds}), "utf-8")
        states[ep_id] = "released"
    return states


def test_a_week_of_long_reels_fits_by_their_short_versions(root, data):  # T100
    states = setup_long_week(root)

    def part(kind, **more):
        return {"kind": kind, "title": f"{kind} тижня", "scene": "fence"} | more

    parts = [part("opening", what="питання", lines=new(["odarka"], 3))]
    for n in range(1, 7):
        parts.append(part("moment", moment=n))
        parts.append(part("bridge", what="чому", lines=new(["hryts"], 3)))
    parts[-1]["kind"] = "finale"
    b, fake = brain(root, data, answer(parts=parts))
    episode = yaml.safe_load(sunday.write(b, SATURDAY, states).read_text("utf-8"))
    assert len(fake.stdins) == 1  # taken at once: 6 x 21 s and the new lines
    assert sunday.LENGTH[0] <= episode["estimate_s"] <= sunday.LENGTH[1]
    moments = [(p, lines) for p, lines in sunday.parts(episode) if p["kind"] == "moment"]
    assert [p["reel"] for p, _ in moments][:2] == ["001-20261221-short", "002-20261222-short"]
    assert [ln["ua"] for ln in moments[0][1]] == [f"Ролик 1, рядок {n}." for n in (1, 2, 5, 20)]
    assert all(p["tempo"] == 1.05 for p, _ in moments)  # their clips keep their tempo
    assert "Ролик 1, рядок 3." not in fake.stdins[0]


@pytest.mark.parametrize(("count", "why"), [(2, "add new lines"), (20, "cut new lines")])
def test_a_script_under_4_or_over_6_minutes_goes_back(root, data, count, why):
    setup_week(root)
    _, fake = write(root, data, answer(count), answer())
    assert why in fake.stdins[1]


def test_a_new_line_that_fails_the_authenticity_check_goes_back(root, data):
    setup_week(root)
    bad = answer()
    bad["parts"][0]["lines"][0] = {"who": "hryts", "ua": "Куме, дзвона нема!"}
    bad["parts"][2]["lines"][0] = {"who": "odarka", "ua": WORDS, "flavour": "folk:nope"}
    _, fake = write(root, data, bad, answer())
    assert "new lines[1].ua: hryts is nobody's кум" in fake.stdins[1]
    assert "new lines: lines[9].flavour: folk:nope is not in the folk library" in fake.stdins[1]


def test_moments_out_of_order_or_back_to_back_go_back(root, data):
    setup_week(root)
    bad = answer()
    parts = bad["parts"]
    parts[1], parts[3] = parts[3], parts[1]
    del parts[4]
    _, fake = write(root, data, bad, answer())
    assert "the released reels in order [1, 2, 4]" in fake.stdins[1]
    assert "a bridge between every two moments" in fake.stdins[1]


def test_no_plan_or_no_released_reel_writes_nothing(root, data):
    (root / "episodes").mkdir()
    b, _ = brain(root, data)
    with pytest.raises(sunday.SundayError, match="no week plan"):
        sunday.write(b, SATURDAY, {})
    week.save(root, stored_plan())
    with pytest.raises(sunday.SundayError, match="no reel"):
        sunday.write(b, SATURDAY, {})


def test_chapters_start_at_zero_and_name_each_moment():
    episode = {
        "parts": [
            {"kind": "opening", "title": "Дзвона нема", "start": 0, "count": 2},
            {"kind": "moment", "title": "Хто бачив", "start": 2, "count": 1},
            {"kind": "bridge", "title": "Уночі", "start": 3, "count": 1},
            {"kind": "moment", "title": "Чорт", "start": 4, "count": 1},
            {"kind": "finale", "title": "Дзвін знайшовся", "start": 5, "count": 1},
        ],
        "lines": [{}] * 6,
    }
    starts = [0, 300, 900, 2700, 3000, 6000]  # frames at 30 fps; moment 2 at 100 s
    timeline = {"fps": 30, "lines": [{"index": i, "start": s} for i, s in enumerate(starts)]}
    assert sunday.chapters(episode, timeline) == (
        "0:00 Дзвона нема\n0:30 Хто бачив\n1:40 Чорт\n3:20 Дзвін знайшовся"
    )


# --- the build ----------------------------------------------------------------------------


def test_the_long_script_for_the_director_has_parts_and_reuses_the_reels(root, data):
    setup_week(root)
    path, _ = write(root, data, answer())
    reel = root / "out" / "001-20261221"  # moment 1 keeps its reel's plan and script
    lines = reel_lines(1, REELS[1])
    script = {
        "beats": [
            {"id": "b1", "role": "hook", "summary": "s", "events": [
                {"kind": "action", "id": "a1", "who": ["hryts"], "text": "Гриць заходить."},
                *[{"kind": "line", "id": f"l{i}", "speaker": ln["who"], "text": ln["ua"]}
                  for i, ln in enumerate(lines)],
                {"kind": "action", "id": "a2", "text": "Тиша.", "payoff": True},
            ]},
        ],
    }  # fmt: skip
    (reel / "script.v1.json").write_text(json.dumps(script, ensure_ascii=False), "utf-8")
    (reel / "shotplan.json").write_text("{}", "utf-8")
    # every part but moment 1 has no kept plan: the beats job on its own lines
    shapes = []
    for n_lines in (8, 8, 3, 8, 3, 8):  # opening, bridge, m2, bridge, m4, finale
        beat_list = [{"role": "hook", "summary": "s", "events": [{"kind": "line", "line": 0}]}]
        rest = [{"kind": "line", "line": i} for i in range(1, n_lines)]
        rest.append({"kind": "action", "text": "Тиша.", "payoff": True})
        beat_list.append({"role": "payoff", "summary": "p", "events": rest})
        shapes.append({"beats": beat_list})
    b, _ = brain(root, data, *shapes)
    doc_path, reuse = beats.write_long(b, path)
    doc = json.loads(doc_path.read_text("utf-8"))
    assert doc["contract"] == "script/v1.3" and doc["style"] == "lively-comedy-long"
    assert reuse == [(reel / "shotplan.json", reel / "script.v1.json")]
    assert [p["kind"] for p in doc["parts"]][:2] == ["opening", "moment"]
    assert doc["parts"][1]["reel"] == "001-20261221"
    ids = [e["id"] for b2 in doc["beats"] for e in b2["events"] if e["kind"] == "line"]
    assert ids == [f"l{i}" for i in range(len(ids))]  # every line once, in the long order
    assert len({e["id"] for b2 in doc["beats"] for e in b2["events"]}) == sum(
        len(b2["events"]) for b2 in doc["beats"]
    )
    episode = yaml.safe_load(path.read_text("utf-8"))
    where = beats.places(doc, episode)
    assert where["p3b1"] == "well" and where["p5b1"] == "tavern"
    cmd = build.director_command(
        root, "uv", doc_path, root / "plan.json", [], [], beats.STYLE_LONG, reuse
    )
    assert cmd[cmd.index("--style") + 1] == "lively-comedy-long"
    assert cmd[cmd.index("--reuse") + 1 : cmd.index("--reuse") + 3] == [
        str(reel / "shotplan.json"),
        str(reel / "script.v1.json"),
    ]


def fake_video(path, seconds):
    """A 1080x1920 30 fps h264 + 48 kHz aac file of `seconds`: two seconds of a moving test
    picture looped without encoding again, so a 4-minute file takes a few seconds."""
    two = path.with_name("two.mp4")
    run = ["ffmpeg", "-v", "error", "-y"]
    subprocess.run(
        [*run, "-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30:duration=2",
         "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(two)],
        check=True,
    )  # fmt: skip
    subprocess.run(
        [*run, "-stream_loop", str(int(seconds // 2)), "-i", str(two), "-f", "lavfi", "-i",
         f"sine=frequency=220:sample_rate=48000:duration={seconds}", "-c:v", "copy",
         "-c:a", "aac", "-shortest", str(path)],
        check=True,
    )  # fmt: skip
    two.unlink()


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_a_fake_weeks_build_passes_check_and_releases_as_long(root, data, tmp_path):
    setup_week(root)
    path, _ = write(root, data, answer())
    episode = yaml.safe_load(path.read_text("utf-8"))
    out = root / "out" / episode["id"]
    out.mkdir(parents=True, exist_ok=True)
    fake_video(out / "video.mp4", 250)
    results = check(path, root)
    assert all(r.ok for r in results), [r for r in results if not r.ok]
    lines = [{"index": i, "start": i * 200} for i in range(len(episode["lines"]))]
    (out / "timeline.json").write_text(json.dumps({"fps": 30, "lines": lines}), "utf-8")

    class Queue:
        def get(self, _):
            return {"state": "approved"}

    now = dt.datetime(2026, 12, 27, 17, 0, tzinfo=dt.UTC)
    plan = release.prepare(path, root, now=now, queue=Queue())
    manifest = json.loads(plan.manifest)
    assert manifest["format"] == "long" and plan.long
    post = plan.post.decode("utf-8")
    assert post.startswith("Цілий тиждень") and "\n\n0:00 Дзвона нема\n" in post

    made = []

    def gh(cmd, **_):
        made.append(cmd)
        return subprocess.CompletedProcess(cmd, 1 if cmd[2] == "view" else 0, "", "")

    release.publish(plan, runner=gh)
    files = [arg.rsplit("/", 1)[-1] for arg in made[1] if arg.startswith("/")]
    # Every account of the project publishes in Ukrainian: without the pair postpilot refuses it.
    assert {"video.mp4", "video_ua.mp4", "post_ua.txt"} <= set(files)
    assert release.send_copy(plan, root) is None


def test_a_reel_length_is_refused_for_the_long_episode(root, data):
    setup_week(root)
    path, _ = write(root, data, answer())
    episode = yaml.safe_load(path.read_text("utf-8"))
    out = root / "out" / episode["id"]
    out.mkdir(parents=True, exist_ok=True)
    fake_video(out / "video.mp4", 20)
    failed = [r.name for r in check(path, root) if not r.ok]
    assert failed == ["duration"]


# --- the cycle ----------------------------------------------------------------------------


def saturday_cycle(root, monkeypatch, fail=None):
    bot = Bot(root)
    bot.store = StoreWithGet()
    bot.store.all = lambda: [{"episode": k, "state": v} for k, v in STATES.items()]
    previews, built, commits = [], [], []
    cycle = DailyCycle(bot)
    written = root / "episodes" / "006-20261227" / "episode.yaml"

    def write(brain, day, states):
        if fail == "write":
            raise RuntimeError("no")
        written.parent.mkdir(parents=True)
        episode = {"id": "006-20261227", "format": "long", "date": SUNDAY}
        written.write_text(yaml.safe_dump(episode), "utf-8")
        return written

    def make(path, now=None):
        if fail == "build":
            from hivewood.cycle import CycleError

            raise CycleError("output checks failed: duration")
        built.append(path)
        return True

    monkeypatch.setattr(sunday, "write", write)
    monkeypatch.setattr(cycle, "_build", make)
    monkeypatch.setattr(cycle, "_needs_build", lambda path: True)
    monkeypatch.setattr(cycle, "_preview", previews.append)
    monkeypatch.setattr(cycle, "_commit", lambda paths, msg: commits.append(msg))
    monkeypatch.setattr("hivewood.brain.Brain", lambda root: object())
    return cycle, bot, previews, built, written


def test_saturday_writes_builds_and_previews_the_sunday_episode(root, monkeypatch):
    setup_week(root)
    cycle, bot, previews, built, written = saturday_cycle(root, monkeypatch)
    cycle._sunday(dt.datetime.combine(SATURDAY, dt.time(19), BERLIN))
    assert built == [written] and previews == [written]
    cycle._sunday(dt.datetime.combine(SATURDAY, dt.time(19, 15), BERLIN))
    assert len(previews) == 2  # the same episode again: the preview step is idempotent
    assert cycle._long(written)
    # Sunday's slot is the long episode, no review and no ideas
    assert cycle._episode_for(SUNDAY) == written
    assert cycle._write_episode(dt.datetime.combine(SUNDAY, dt.time(9), BERLIN)) == written


@pytest.mark.parametrize("fail", ["write", "build"])
def test_a_failed_sunday_episode_is_told_once_and_sunday_takes_a_reel(root, monkeypatch, fail):
    setup_week(root)
    cycle, bot, previews, _, written = saturday_cycle(root, monkeypatch, fail)
    for minute in (0, 15):
        cycle._sunday(dt.datetime.combine(SATURDAY, dt.time(19, minute), BERLIN))
    assert previews == []
    assert len(bot.telegram.sent) == 1 and "у неділю вийде звичайний ролик" in bot.telegram.sent[0]
    if fail == "build":
        assert bot.store.dropped == ["006-20261227"]
        assert cycle._episode_for(SUNDAY) is None  # the reel of the day takes the slot


def test_no_plan_no_sunday_episode(root, monkeypatch):
    (root / "episodes").mkdir()
    cycle, bot, previews, built, _ = saturday_cycle(root, monkeypatch)
    cycle._sunday(dt.datetime.combine(SATURDAY, dt.time(19), BERLIN))
    assert built == previews == bot.telegram.sent == []


def test_every_shot_is_placed_in_its_parts_scene(tmp_path):
    script = {"parts": [{"beats": ["p1b1"]}, {"beats": ["p2b1", "p2b2"]}]}
    episode = {
        "parts": [
            {"kind": "opening", "scene": "fence", "start": 0, "count": 1},
            {"kind": "bridge", "scene": "well", "start": 1, "count": 1},
        ],
        "lines": [{}, {}],
    }
    plan = tmp_path / "plan.json"
    shots = [{"id": "s1", "beat_id": "p1b1"}, {"id": "s2", "beat_id": "p2b2"}]
    plan.write_text(json.dumps({"shots": shots}), "utf-8")
    (tmp_path / "script.json").write_text(json.dumps(script), "utf-8")
    build.place_shots(plan, tmp_path / "script.json", episode)
    assert [s["place"] for s in json.loads(plan.read_text("utf-8"))["shots"]] == ["fence", "well"]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_a_video_too_big_for_telegram_gets_a_smaller_preview_copy(tmp_path):
    from hivewood.bot import preview_copy

    video = tmp_path / "video.mp4"
    fake_video(video, 20)
    assert preview_copy(video) == video  # small enough: sent as it is
    small = preview_copy(video, limit=video.stat().st_size // 2)
    assert small.name == "preview.mp4" and small.stat().st_size < video.stat().st_size


def test_a_rejected_sunday_episode_is_dropped_not_reworked(root, monkeypatch):
    setup_week(root)
    path = root / "episodes" / "006-20261227" / "episode.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump({"id": "006-20261227", "format": "long"}), "utf-8")
    bot = Bot(root)
    dropped = []
    bot.store = StoreWithGet()
    bot.store.all = lambda: [{"episode": "006-20261227", "state": "rejected"}]
    bot.store.drop = dropped.append
    DailyCycle(bot)._rejections(dt.datetime.combine(SUNDAY, dt.time(9), BERLIN))
    assert dropped == ["006-20261227"] and "звичайний ролик" in bot.telegram.sent[0]


def test_a_moment_takes_its_reels_own_voice_clips(tmp_path):
    """The reel's clips go into the long episode's cache under its line numbers, so the
    moment sounds as released and fits the reel's kept shots to the frame."""
    from hivewood.voices import Base, Voice, clip_key, reel_clips

    voices = {w: Voice(w, Base(w, presets=("p",))) for w in ("odarka", "hryts")}
    lines = [{"who": "hryts", "ua": "Нове."}, {"who": "odarka", "ua": "Як у ролику."}]
    episode = {
        "format": "long",
        "parts": [
            {"kind": "opening", "start": 0, "count": 1},
            {"kind": "moment", "reel": "004-x", "start": 1, "count": 1},
        ],
        "lines": lines,
    }
    key = clip_key("Як у ролику.", voices["odarka"], tmp_path)
    reel = tmp_path / "work" / "004-x" / "voices"
    reel.mkdir(parents=True)
    (reel / f"00-odarka-{key}.wav").write_bytes(b"RIFF reel")
    out = tmp_path / "work" / "009-long" / "voices"
    assert reel_clips(episode, voices, out, tmp_path) == [f"01-odarka-{key}.wav"]
    assert (out / f"01-odarka-{key}.wav").read_bytes() == b"RIFF reel"
    assert reel_clips(episode | {"format": None}, voices, out, tmp_path) == []

    # T90, T100: a reel voiced at its own tempo keeps it in the week's episode
    fast = replace(voices["odarka"], tempo=1.05)
    was = clip_key("Як у ролику.", fast, tmp_path)
    (reel / f"00-odarka-{was}.wav").write_bytes(b"RIFF fast")
    episode["parts"][1]["tempo"] = 1.05
    (out / f"01-odarka-{key}.wav").unlink()
    assert reel_clips(episode, voices, out, tmp_path) == [f"01-odarka-{key}.wav"]
    assert (out / f"01-odarka-{key}.wav").read_bytes() == b"RIFF fast"
