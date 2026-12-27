"""T73, T75, T103: every sound and the melodies from ElevenLabs by its quota; never a failure.

The fake engine plays assembly T23: with the quota file saying 0 left it makes nothing and
prints the entry (exit 0); with credits it writes the WAV and its sidecar.
One test runs the real assembly clone (when this machine has one) with a 0-left quota file.
"""

import json
import logging
import os
import shutil
import subprocess
import wave
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from hivewood import assets, build, eleven, melodies
from test_assets import EP, OURS, SCHEMA, make_root, plan, voice

REPO = Path(__file__).resolve().parents[1]
ID = "000-sample"


@pytest.fixture
def root(tmp_path, monkeypatch):
    return make_root(tmp_path, monkeypatch)


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(eleven, "SFX_RETRY_WAIT", 0)


def tone(path: Path, seconds: float = 0.5) -> None:
    """A square wave, loud enough not to be taken for silence."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes((b"\x00\x10" * 50 + b"\x00\xf0" * 50) * int(441 * seconds))


def sidecar(wav: Path, kind: str, credits: float = 80.0) -> Path:
    import hashlib

    doc = {
        "contract": "gen/v1.1",
        "id": wav.stem,
        "kind": kind,
        "source": "elevenlabs",
        "model": "fixture",
        "prompt": "fixture",
        "parameters": {},
        "plan": "starter",
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "credits": credits,
        "credits_measured": True,
        "sha256": hashlib.sha256(wav.read_bytes()).hexdigest(),
        "licence": "ElevenLabs starter plan terms (commercial use)",
        "commercial": True,
        "ai_generated": True,
    }
    side = wav.with_name(wav.stem + ".gen.json")
    side.write_text(json.dumps(doc), "utf-8")
    return side


class Quota:
    """A fake `Assembly` for the ElevenLabs commands: `left` 0 makes nothing (as assembly
    T23 with a quota file saying 0 left), else it makes the files."""

    def __init__(self, left: float):
        self.left = left
        self.calls: list[tuple[str, ...]] = []

    def run(self, *args, timeout):
        self.calls.append(args)
        if args[0] == "sfx":
            listing = yaml.safe_load(Path(args[args.index("--list") + 1]).read_text("utf-8"))
            folder = Path(args[args.index("--assets") + 1])
            entries = []
            for item in listing["sounds"]:
                if self.left > 0:
                    wav = folder / "generated/sfx" / f"{item['id']}.wav"
                    tone(wav)
                    sidecar(wav, "sound")
                entries.append({"id": item["id"], "audio": f"generated/sfx/{item['id']}.wav"})
            return yaml.safe_dump({"sounds": entries})
        if args[0] == "music":
            folder = Path(args[args.index("--assets") + 1]).parent
            self.env_seen = (folder / ".env").exists()
            if self.left > 0:
                name = args[args.index("--id") + 1]
                wav = folder / f"generated/music/{name}.wav"
                tone(wav, 20.0)
                sidecar(wav, "music", 900.0)
            entry = {
                "id": "bed",
                "audio": "generated/music/bed.wav",
                "source": "ElevenLabs music (generated)",
                "licence": "ElevenLabs starter plan terms (commercial use)",
                "commercial": True,
                "ai_generated": True,
            }
            return yaml.safe_dump({"music": [entry]})
        raise AssertionError(f"unexpected assembly {args}")


SHOTS = plan(
    {"id": "s1", "frame": [], "sound": "steps"},
    {"id": "s2", "frame": [], "sound": "creak"},
    {"id": "s3", "frame": [], "sound": "cow moo"},
    {"id": "s4", "frame": [], "sound": "distant thunder"},
)
# The sample's line `sfx` is `alarm`; then the plan's sounds; thunder is made from its text.
ASKED = ["alarm", "steps", "creak", "cow-moo", "distant-thunder"]


def build_reel(root: Path, engine) -> dict:
    """What `through_assembly` does around the director: sounds, assets, music."""
    plan_path = root / "out" / ID / "shotplan.json"
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(json.dumps(SHOTS), "utf-8")
    episode = yaml.safe_load((root / EP / "episode.yaml").read_text("utf-8"))
    build.eleven_sounds(engine, root, plan_path, episode)
    path, lost = assets.write(root, root / EP, plan_path)
    melodies.add(engine, root, plan_path, path, episode)
    assert lost == []
    return yaml.safe_load(path.read_text("utf-8"))


def test_every_sound_is_elevenlabs_and_any_text_is_one():
    found = eleven.load(REPO)
    assert list(found.sounds)[: len(OURS)] == OURS  # tuned prompts for the old ids
    rak = eleven.resolve(REPO, "a crayfish whistles on a hill")  # T76: any sound at all
    assert rak.id == "a-crayfish-whistles-on-a-hill" and "crayfish whistles" in rak.prompt
    assert eleven.resolve(REPO, "door creaks").id == "door-creaks"  # its own words, no list
    assert eleven.resolve(REPO, "свист") is None  # no English words: no id
    for sound in found.sounds.values():
        assert sound.prompt and (sound.duration is None or 0.5 <= sound.duration <= 30)
    assert next(iter(found.moods)) == "playful" and all(found.moods.values())
    assert found.levels == {"gain_db": -6.0, "duck_db": -4.0}
    assert not (REPO / "src/hivewood/sfx.py").exists()  # the synthesized sounds are gone


def test_quota_0_left_renders_without_the_sounds_and_music(root, caplog):
    voice(root)
    (root / ".env").write_text("ELEVENLABS_API_KEY=fixture\n")
    engine = Quota(left=0)
    with caplog.at_level(logging.WARNING, logger="hivewood"):
        doc = build_reel(root, engine)
    Draft202012Validator(SCHEMA).validate(doc)
    base = root / "out" / ID
    assert [s["id"] for s in doc["sounds"]] == ASKED
    for sound in doc["sounds"]:  # named, still to come: assembly skips a missing generated file
        assert sound["audio"].startswith("generated/sfx/") and "ElevenLabs" in sound["source"]
        assert not (base / sound["audio"]).exists() and "fallback" not in sound
    assert not (base / "sounds").exists()  # no old synthesized sound anywhere
    assert "music" not in doc  # no melody made: no music
    assert not (base / ".env").exists()  # the link to the key is gone
    assert "goes without" in caplog.text and "no music" in caplog.text
    asked = yaml.safe_load((root / eleven.LIST).read_text("utf-8"))["sounds"]
    assert [s["id"] for s in asked] == ASKED
    thunder = asked[-1]
    assert "distant thunder" in thunder["prompt"] and "duration" not in thunder
    assert [c[0] for c in engine.calls] == ["sfx", "sfx", "music"]  # T89: asked twice, no more


def test_with_credits_the_generated_files_are_used_and_the_bed_is_loud(root):
    voice(root)
    (root / ".env").write_text("ELEVENLABS_API_KEY=fixture\n")
    engine = Quota(left=11960)
    doc = build_reel(root, engine)
    Draft202012Validator(SCHEMA).validate(doc)
    base = root / "out" / ID
    by_id = {s["id"]: s for s in doc["sounds"]}
    steps = by_id["steps"]
    assert steps["audio"] == "generated/sfx/steps.wav" and steps["ai_generated"] is True
    assert (base / steps["audio"]).read_bytes() == (root / "generated/sfx/steps.wav").read_bytes()
    assert all((base / s["audio"]).is_file() for s in doc["sounds"])
    copy = json.loads((base / "generated/sfx/steps.gen.json").read_text("utf-8"))
    assert copy["credits"] == 0.0 and copy["credits_measured"] is False  # counted once
    bed = doc["music"][0]
    assert bed["audio"] == "generated/music/bed.wav" and (base / bed["audio"]).is_file()
    assert (bed["gain_db"], bed["duck_db"]) == (-6.0, -4.0)  # louder than assembly's -18 / -10
    assert doc["contract"] == "assets/v1.4"
    assert engine.env_seen and not (base / ".env").exists()


def test_a_made_sound_is_reused_with_no_call(root):
    voice(root)
    build_reel(root, Quota(left=100))
    again = Quota(left=0)
    doc = build_reel(root, again)
    assert {s["id"]: s["audio"] for s in doc["sounds"]}["steps"] == "generated/sfx/steps.wav"
    assert again.calls == [] and doc["music"]  # every sound and the melody are made (T103)


def test_a_sound_refused_once_is_asked_for_again(root, caplog):
    """T89: 027 lost assembly to one refused call; the same call a while later made it."""

    class Blip(Quota):
        def run(self, *args, timeout):
            out = super().run(*args, timeout=timeout)
            if args[0] == "sfx" and len(self.calls) == 1:
                (root / "generated/sfx/creak.wav").unlink()
                (root / "generated/sfx/creak.gen.json").unlink()
            return out

    voice(root)
    engine = Blip(left=11960)
    with caplog.at_level(logging.WARNING, logger="hivewood.eleven"):
        build_reel(root, engine)
    assert [c[0] for c in engine.calls] == ["sfx", "sfx", "music"]
    asked = yaml.safe_load((root / eleven.LIST).read_text("utf-8"))["sounds"]
    assert [s["id"] for s in asked] == ["creak"]  # only what the first call left unmade
    assert (root / "generated/sfx/creak.wav").is_file() and "goes without" not in caplog.text


def test_a_broken_engine_never_fails_the_build(root):
    voice(root)

    class Broken:
        def run(self, *args, timeout):
            raise RuntimeError("network down")

    doc = build_reel(root, Broken())
    assert [s["id"] for s in doc["sounds"]] == ASKED and "music" not in doc


def test_no_catalogue_no_call(tmp_path):
    engine = Quota(left=100)
    (tmp_path / "plan.json").write_text(json.dumps(SHOTS))
    (tmp_path / "assets.yaml").write_text("contract: assets/v1.2\n")
    paths = (tmp_path / "plan.json", tmp_path / "assets.yaml")
    made = melodies.add(engine, tmp_path, *paths, {"id": ID})
    assert made is False
    assert engine.calls == []


def test_voices_and_lines_never_come_from_elevenlabs(root):
    voice(root)
    doc = build_reel(root, Quota(left=100))
    for entry in doc["voice"]:
        assert entry["audio"].startswith("voices/")


ASSEMBLY = Path(os.environ.get("ASSEMBLY_HOME") or "~/.local/share/assembly").expanduser()


@pytest.mark.skipif(
    not (ASSEMBLY / "src/assembly/quota.py").exists() or shutil.which("uv") is None,
    reason="no assembly clone with T23 here",
)
def test_the_real_assembly_with_0_left_makes_nothing_and_exits_0(tmp_path):
    quota = tmp_path / "quota.json"
    quota.write_text(
        json.dumps(
            {
                "contract": "eleven-quota/v1",
                "updated": datetime.now(UTC).isoformat(timespec="seconds"),
                "account_left": 0.0,
                "projects": {"hivewood": {"root": str(tmp_path), "left": 0.0}},
            }
        )
    )
    listing = tmp_path / "list.yaml"
    item = {"id": "steps", "prompt": "steps"}
    listing.write_text(yaml.safe_dump({"sounds": [item]}))
    done = subprocess.run(
        ["uv", "run", "--quiet", "--project", str(ASSEMBLY), "assembly", "sfx",
         "--list", str(listing), "--assets", str(tmp_path)],
        capture_output=True, text=True, timeout=300, check=False,
        env={**os.environ, "ASSEMBLY_ELEVEN_QUOTA": str(quota)},
    )  # fmt: skip
    assert done.returncode == 0, done.stderr
    assert yaml.safe_load(done.stdout)["sounds"][0]["id"] == "steps"
    assert eleven.made(tmp_path, "steps") is None
