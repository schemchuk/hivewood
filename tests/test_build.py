"""T36, T96: through assembly, our own render only when asked (fakes; CI has no clones)."""

import json
import logging
import os
import shutil
from pathlib import Path

import pytest
import yaml

from hivewood import assets, beats, build, eleven, style
from hivewood.assembly import AssemblyError, Capabilities

REPO = Path(__file__).resolve().parent.parent
ID = "002-20261201"


# The director's shot vocabulary, as its schema lists it (a fake clone has no real one).
PLAN_SCHEMA = {
    "$defs": {
        "shot": {
            "properties": {
                "size": {"enum": ["wide", "medium", "close"]},
                "angle": {"enum": ["eye", "high", "overhead", "pov"]},
                "move": {"enum": ["static", "pan", "crane", "orbit"]},
                "transition": {"enum": ["cut", "dissolve", "whip"]},
            }
        }
    }
}
# What a remotion-2d assembly of cycle 3 says (`assembly capabilities --json`).
CAPS = Capabilities(
    adapter="remotion-2d",
    sizes=("wide", "medium", "close"),
    angles=("eye", "high"),
    moves=("static", "pan"),
    transitions=("cut", "dissolve", "whip"),
    poses=("idle", "talking"),
    movements=("walk",),
)


@pytest.fixture
def root(tmp_path, monkeypatch):
    """A repo with one episode, a fake director clone and fake beats/assets."""
    (tmp_path / "sounds").mkdir()
    folder = tmp_path / "episodes" / ID
    folder.mkdir(parents=True)
    (folder / "episode.yaml").write_text(yaml.safe_dump({"id": ID}), "utf-8")
    out = tmp_path / "out" / ID
    out.mkdir(parents=True)

    def write_script(brain, episode_path, style=None):
        assert episode_path.name == "episode.yaml"  # beats.write reads the file itself
        path = out / "script.v1.json"
        path.write_text("{}", "utf-8")
        return path

    def write_assets(root_, episode_path, plan_path, style_override=None):
        assert plan_path == out / build.PLAN
        path = out / "assets.yaml"
        path.write_text("contract: assets/v1.2\n", "utf-8")
        return path, []

    monkeypatch.setattr(beats, "write", write_script)
    monkeypatch.setattr(assets, "write", write_assets)
    director = tmp_path / "director"
    director.mkdir()
    (director / "pyproject.toml").write_text("[project]\nname = 'director'\n")
    (director / "schema").mkdir()
    (director / "schema" / "shotplan.v1.json").write_text(json.dumps(PLAN_SCHEMA), "utf-8")
    monkeypatch.setenv("DIRECTOR_HOME", str(director))
    fake_uv(tmp_path, monkeypatch)
    return tmp_path


def fake_uv(tmp_path, monkeypatch, code=0):
    """A `uv` that records the director's arguments and writes the plan to `--out`."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    uv = bin_dir / "uv"
    uv.write_text(
        "#!/bin/sh\n"
        f'printf "%s\\n" "$@" > "{tmp_path}/director-args.txt"\n'
        f"[ {code} -ne 0 ] && {{ echo 'style check failed: shot 3' >&2; exit {code}; }}\n"
        'while [ $# -gt 0 ]; do [ "$1" = --out ] && echo "{}" > "$2"; shift; done\n'
    )
    uv.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")


class Engine:
    """A fake `Assembly`: writes the video, or raises what the real one would."""

    def __init__(self, error=None, caps=CAPS):
        self.error = error
        self.caps = caps
        self.calls = []

    def __call__(self):
        return self

    def capabilities(self):
        return self.caps

    def run(self, *args, timeout):
        self.calls.append((args, timeout))
        if args[0] in ("sfx", "music"):  # T73: nothing made, as with no quota
            return ""
        if self.error:
            raise AssemblyError(self.error)
        out = Path(args[args.index("-o") + 1])
        out.write_bytes(b"assembly video")
        out.with_name(build.RECORD).write_text("{}")
        return "{}"


def own_render(calls):
    def render(episode_path, root):
        calls.append(episode_path)
        (root / "out" / ID / build.VIDEO).write_bytes(b"own video")

    return render


def episode(root):
    return root / "episodes" / ID


def test_assembly_exiting_0_keeps_its_video(root):
    engine, calls = Engine(), []
    (root / "out" / ID / build.STAMP).write_text("old own render\n")
    video, failed = build.make(
        root, episode(root), "assembly", lambda: None, engine, own_render(calls)
    )
    assert failed is None and calls == []
    assert video.read_bytes() == b"assembly video"
    assert (root / "out" / ID / build.RECORD).is_file()
    assert not (root / "out" / ID / build.STAMP).exists()  # our cache never vouches for it
    args, timeout = engine.calls[0]
    assert args[:3] == (
        "render",
        str((root / "out" / ID / build.PLAN).resolve()),
        str((root / "out" / ID / "assets.yaml").resolve()),
    )
    assert args[args.index("--wait") + 1] == str(build.WAIT) and "--json" in args
    assert timeout == build.RENDER_TIMEOUT
    assert build.fallback_note(root, ID) == ""


@pytest.mark.parametrize(
    "error",
    [
        "assembly render ...: exit 3: shot 4: unknown sound 'door-slams'",
        "assembly render ...: no answer in 1500 s",
        "assembly render ...: exit 4: another render holds the lock (waited 600 s)",
    ],
    ids=["non-zero", "timeout", "busy-lock"],
)
def test_assembly_failure_leaves_no_video_and_no_own_render(root, error, caplog):
    calls = []
    (root / "out" / ID / build.VIDEO).write_bytes(b"an older video")
    with caplog.at_level(logging.WARNING, logger="hivewood.build"):
        video, failed = build.make(
            root, episode(root), "assembly", lambda: None, Engine(error), own_render(calls)
        )
    assert video is None and calls == []
    assert failed.stage == "assembly" and error.split(": ")[-1] in failed.reason
    assert "no video" in caplog.text
    assert build.fallback_note(root, ID) == ""
    assert not (root / "out" / ID / build.VIDEO).exists()
    assert not (root / "out" / ID / build.RECORD).exists()


def test_the_note_of_a_render_he_asked_for_says_why(root):
    build.write_fallback_note(root, ID, "assembly: exit 3")
    note = build.fallback_note(root, ID)
    assert note.startswith("⚠️ Запасна збірка за твоєю кнопкою") and "exit 3" in note


def test_a_failing_director_is_named_by_its_stage(root, monkeypatch):
    fake_uv(root, monkeypatch, code=2)
    engine, calls = Engine(), []
    _, failed = build.make(root, episode(root), "assembly", lambda: None, engine, own_render(calls))
    assert failed.stage == "director" and "shot 3" in failed.reason
    assert engine.calls == [] and calls == []


def test_a_failing_beats_job_is_named(root, monkeypatch):
    def broken(brain, episode_path, style=None):
        raise ValueError("beats answer has no payoff")

    monkeypatch.setattr(beats, "write", broken)
    calls = []
    _, failed = build.make(
        root, episode(root), "assembly", lambda: None, Engine(), own_render(calls)
    )
    assert (failed.stage, len(calls)) == ("beats", 0) and "no payoff" in failed.reason


def test_the_lever_own_skips_assembly(root):
    engine, calls = Engine(), []
    (root / "out" / ID / build.FALLBACK).write_text("assembly: old\n")
    _, failed = build.make(root, episode(root), "own", lambda: None, engine, own_render(calls))
    assert failed is None and engine.calls == [] and len(calls) == 1
    assert build.fallback_note(root, ID) == ""  # an old note never reaches today's preview


def test_the_director_may_plan_any_sound(root):  # T76: no list of sounds
    build.make(root, episode(root), "assembly", lambda: None, Engine(), own_render([]))
    args = (root / "director-args.txt").read_text().splitlines()
    assert "--sounds" not in args
    avoid = [args[i + 1] for i, a in enumerate(args) if a == "--avoid"]
    assert avoid == ["angle:overhead,pov", "move:crane,orbit"]
    assert "--moves" not in args  # classic: no movements to tell
    assert args[args.index("direct") + 1] == str((root / "out" / ID / "script.v1.json").resolve())


def test_a_short_version_spends_no_elevenlabs_credits(root, monkeypatch):  # T100
    """Its plan takes only the long version's made sounds, its music is the long one's bed."""
    long = root / "out" / "001-long"
    long.mkdir()
    bought = []
    monkeypatch.setattr(build, "eleven_sounds", lambda *a: bought.append(a))
    shots = [{"sound": "Bottle clink"}, {}, {"sound": "never made"}, {"sound": "Стукіт"}]
    (long / build.PLAN).write_text(json.dumps({"shots": shots}), "utf-8")
    made_sound(root, "bottle-clink")
    path = episode(root) / "episode.yaml"
    path.write_text(yaml.safe_dump({"id": ID, "short_of": "001-long"}), "utf-8")
    engine = Engine()
    build.make(root, episode(root), "assembly", lambda: None, engine, own_render([]))
    args = director_args(root)
    assert args[args.index("--sounds") + 1] == "bottle-clink"
    assert [call[0][0] for call in engine.calls] == ["render"] and bought == []


def director_args(root):
    return (root / "director-args.txt").read_text().splitlines()


def drawn_root(root):
    """The real drawn rig and a `drawn` switch in the fake repo."""
    (root / "characters").mkdir()
    shutil.copyfile(REPO / "characters" / "rig.drawn.yaml", root / "characters/rig.drawn.yaml")
    (root / style.STYLE_YAML).write_text("heroes: drawn\nscenes: classic\n")
    return root


def test_a_capability_dropped_from_assembly_lands_in_avoid(root):
    caps = Capabilities(**{**CAPS.__dict__, "moves": ("static",), "sizes": ("wide", "close")})
    build.make(root, episode(root), "assembly", lambda: None, Engine(caps=caps), own_render([]))
    args = director_args(root)
    avoid = [args[i + 1] for i, a in enumerate(args) if a == "--avoid"]
    assert avoid == ["size:medium", "angle:overhead,pov", "move:pan,crane,orbit"]


def test_drawn_tells_the_director_our_movements(root, monkeypatch):
    drawn_root(root)
    build.make(root, episode(root), "assembly", lambda: None, Engine(), own_render([]), "drawn")
    args = director_args(root)
    assert args[args.index("--moves") + 1] == "walk"  # the rig's moves that assembly renders
    assert args.index("--moves") < args.index("--out")


def test_drawn_with_an_assembly_that_has_no_movements_fails_by_name(root, caplog):
    drawn_root(root)
    caps = Capabilities(**{**CAPS.__dict__, "movements": ()})
    calls = []
    _, failed = build.make(
        root, episode(root), "assembly", lambda: None, Engine(caps=caps), own_render(calls), "drawn"
    )
    assert failed.stage == "assembly" and "meet none of assembly's movements" in failed.reason
    assert not (root / "director-args.txt").exists()  # the director was never asked
    assert calls == []  # our render waits for his word


def test_the_reason_is_taken_from_assemblys_record():
    said = (
        'assembly render a b: exit 1: ..."wall_minutes": 0.0, "failures": [ { "stage": "timing", '
        '"shot_id": "s3", "reason": "the voice makes the reel 20.27 s against the plan\'s 17.5 s",'
        ' "retries": 0 } ], "release_blocked": true }'
    )
    assert build.failures(said) == (
        "timing, shot s3: the voice makes the reel 20.27 s against the plan's 17.5 s"
    )
    assert build.failures("exit 4: busy") == ""


def test_a_logged_out_claude_is_named_for_him(root, monkeypatch):
    """T57: the failure carries the line for Volodymyr."""
    from hivewood.brain import AUTH_MESSAGE, BrainAuthError

    def logged_out(brain, episode_path, style=None):
        raise BrainAuthError()

    monkeypatch.setattr(beats, "write", logged_out)
    calls = []
    _, failed = build.make(
        root, episode(root), "assembly", lambda: None, Engine(), own_render(calls)
    )
    assert failed.stage == "beats" and failed.blocked == AUTH_MESSAGE and calls == []


def test_an_ordinary_failure_is_not_blocked(root, monkeypatch):
    def broken(brain, episode_path, style=None):
        raise ValueError("beats answer has no payoff")

    monkeypatch.setattr(beats, "write", broken)
    _, failed = build.make(root, episode(root), "assembly", lambda: None, Engine(), own_render([]))
    assert failed.blocked == ""


def test_music_comes_before_the_render(root):
    shutil.copyfile(REPO / "sounds" / "eleven.yaml", root / "sounds" / "eleven.yaml")
    engine = Engine()
    video, failed = build.make(
        root, episode(root), "assembly", lambda: None, engine, own_render([])
    )
    assert failed is None and video.read_bytes() == b"assembly video"
    assert [c[0][0] for c in engine.calls] == ["music", "render"]  # no plan sound: no sfx


# T82: the real plan of 025 (the director before its T29 gave shot sounds in Ukrainian).
PLAN_025 = REPO / "tests" / "fixtures" / "director" / "shotplan.025.json"


def made_sound(root, sound):
    sfx = root / "generated" / "sfx"
    sfx.mkdir(parents=True)
    (sfx / f"{sound}.wav").write_bytes(b"RIFF")
    (sfx / f"{sound}.gen.json").write_text("{}")


def planned(monkeypatch, plan_doc):
    """The director's plan is `plan_doc`, written where `direct` would write it."""

    def direct(root_, script, plan, caps, style=None, *rest, **_):
        plan.write_text(json.dumps(plan_doc, ensure_ascii=False), "utf-8")

    monkeypatch.setattr(build, "direct", direct)


def left_sounds(root):
    doc = json.loads((root / "out" / ID / build.PLAN).read_text("utf-8"))
    return [shot.get("sound") for shot in doc["shots"]]


def test_the_real_025_plan_goes_through_assembly_without_its_sounds(root, monkeypatch, caplog):
    doc = json.loads(PLAN_025.read_text("utf-8"))
    texts = assets.plan_sounds(doc)
    assert texts and all(assets.sound_id(t) == "" for t in texts)  # the case of 023-025
    planned(monkeypatch, doc)
    engine, calls = Engine(), []
    with caplog.at_level(logging.WARNING, logger="hivewood.build"):
        video, failed = build.make(
            root, episode(root), "assembly", lambda: None, engine, own_render(calls)
        )
    assert failed is None and calls == [] and video.read_bytes() == b"assembly video"
    assert [c[0][0] for c in engine.calls] == ["render"]  # no sfx call for no id
    assert set(left_sounds(root)) == {None}
    assert all(repr(text) in caplog.text for text in texts)
    assert build.fallback_note(root, ID) == ""
    assert "not English words" in build.sounds_note(root, ID)  # he hears of it in the preview


def test_one_sound_not_made_never_costs_the_reel_assembly(root, monkeypatch):
    """T89: 027 went out by our own render because of one `faint liquid slosh`."""
    shots = [{"id": "s1", "sound": "door creaks open"}, {"id": "s2", "sound": "faint liquid slosh"}]
    planned(monkeypatch, {"shots": shots})
    monkeypatch.setattr(eleven, "SFX_RETRY_WAIT", 0)
    made_sound(root, "door-creaks-open")
    engine, calls = Engine(), []  # its sfx makes nothing, as with no quota
    video, failed = build.make(
        root, episode(root), "assembly", lambda: None, engine, own_render(calls)
    )
    assert failed is None and calls == [] and video.read_bytes() == b"assembly video"
    assert [c[0][0] for c in engine.calls] == ["sfx", "sfx", "render"]
    assert left_sounds(root) == ["door creaks open", None]  # only the lost one is silent
    assert "faint-liquid-slosh" in build.sounds_note(root, ID)


def test_a_chance_failure_gets_assembly_once_more(root, monkeypatch):
    class Once(Engine):
        def run(self, *args, timeout):
            if args[0] == "render" and not any(c[0][0] == "render" for c in self.calls):
                self.calls.append((args, timeout))
                raise AssemblyError("network down")
            return super().run(*args, timeout=timeout)

    engine, calls = Once(), []
    video, failed = build.make(
        root, episode(root), "assembly", lambda: None, engine, own_render(calls)
    )
    assert failed is None and calls == [] and video.read_bytes() == b"assembly video"
    assert build.fallback_note(root, ID) == ""


def test_made_plan_sounds_go_on_to_the_render(root, monkeypatch):
    planned(monkeypatch, {"shots": [{"id": "s1", "sound": "door creaks open"}]})
    made_sound(root, "door-creaks-open")
    engine = Engine()
    video, failed = build.make(
        root, episode(root), "assembly", lambda: None, engine, own_render([])
    )
    assert failed is None and video.read_bytes() == b"assembly video"
    assert [c[0][0] for c in engine.calls] == ["render"]  # made already: no sfx call
    assert left_sounds(root) == ["door creaks open"] and build.sounds_note(root, ID) == ""


def test_many_bad_sounds_still_fit_the_preview(root, monkeypatch, caplog):
    monkeypatch.setattr(eleven, "SFX_RETRY_WAIT", 0)
    shots = [{"id": f"s{i}", "sound": f"тріск номер {'і' * i} у печі"} for i in range(1, 16)]
    shots.append({"id": "s99", "sound": "door creaks open"})
    planned(monkeypatch, {"shots": shots})
    with caplog.at_level(logging.WARNING, logger="hivewood.build"):
        build.make(root, episode(root), "assembly", lambda: None, Engine(), own_render([]))
    note = build.sounds_note(root, ID)
    assert "not English words" in note and "more" in note and len(note) < 400
    assert "did not make: door-creaks-open" in note  # both kinds reach the preview
    assert all(repr(s["sound"]) in caplog.text for s in shots[:-1])  # the log has them all
