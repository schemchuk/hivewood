"""T81: guest heroes by need, kept in a jar for reuse (his words 2026-12-21, spec F36).
A guest is built from a villager's drawn art and rig with a voice mix of its own, passes the
pose check like any hero, goes into the jar and comes back by its key; two guests are refused."""

import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

from hivewood import audition, beats, guests, heroes, voices
from hivewood.episode import World, validate, validate_path
from test_voices import write_wav

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "episodes/000-sample/episode.yaml"
# median F0 of the HolosTTS presets, as `hivewood audition` measures them
PITCH = {
    **{f"Speaker_{n}": 100.0 + n for n in (0, 1, 11, 16, 18, 21, 24, 29, 34, 35, 36, 42, 53)},
    **{f"Speaker_{n}": 100.0 + n for n in (56, 69, 84)},
    **{f"Speaker_{n}": 200.0 + n for n in (3, 12, 17, 26, 30, 37, 43, 59, 67, 78)},
    "Гаська Шиян": 244.2,
}
PARASKA = {
    "key": "paraska",
    "name": "баба Параска",
    "who": "сусідка з того краю села, все знає першою",
    "look": "стара в синій хустці, червона запаска",
    "build": "woman",
    "hair": "grey",
    "hat": "kerchief",
    "beard": "none",
    "skin": "pale",
    "nose": "button",
    "brows": "arched",
    "eyes": "sly",
    "mark": "wrinkles",
    "shirt": "white",
    "over": "red",
    "trousers": "navy",
    "boots": "brown",
    "trim": "blue",
    "voice": "old_woman",
}
MYTAR = PARASKA | {
    "key": "mytar",
    "name": "митар",
    "who": "збирач податку з району",
    "look": "у картузі, з вусами",
    "build": "man",
    "hair": "black",
    "hat": "cap",
    "beard": "moustache",
    "skin": "tan",
    "nose": "potato",
    "brows": "frown",
    "eyes": "small",
    "mark": "mole",
    "voice": "male",
}


@pytest.fixture
def root(tmp_path):
    for rel in ("characters", "animation/src/heroes", "scenes", "art/drawn"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    (tmp_path / "characters/guests.yaml").unlink(missing_ok=True)
    shutil.rmtree(tmp_path / guests.ART, ignore_errors=True)
    (tmp_path / "recordings").mkdir()
    write_wav(tmp_path / "recordings/volodymyr.wav")
    pitch = tmp_path / "work/audition/presets.json"
    pitch.parent.mkdir(parents=True)
    pitch.write_text(json.dumps(PITCH), encoding="utf-8")
    return tmp_path


def _episode(guest: dict | None, *speakers: str) -> dict:
    ep = yaml.safe_load(SAMPLE.read_text(encoding="utf-8"))
    for who in speakers:
        ep["lines"].append({"who": who, "ua": "Добрий день у хату!"})
    if guest is not None:
        ep["guest"] = guest
    return ep


def test_a_guest_builds_and_passes_the_pose_check(root):
    got = guests.collect(root, _episode(PARASKA, "paraska") | {"id": "030-paraska"})
    assert got is not None and got.since == "030-paraska" and got.base == "odarka"
    for view in guests.VIEWS:
        assert (root / got.svg(view)).is_file()
    rig = heroes.load(root, drawn=True)
    guest, base = rig.heroes["paraska"], rig.heroes["odarka"]
    assert guest.svg == "art/drawn/guests/paraska.svg"
    assert guest.poses == base.poses and guest.legs == base.legs and guest.knees
    assert guest.views["side"].svg == "art/drawn/guests/paraska-side.svg"
    cast = set(World.load(root).heroes)
    assert "paraska" in cast
    assert heroes.problems(root, cast, drawn=True) == []  # every part id, every view
    plan = heroes.drawn_check_plan(rig)
    assert {m["move"] for s in plan["shots"] for m in s["moves"] if m["who"] == "paraska"} == {
        m for m in base.poses if m in heroes.CYCLES
    }


def test_the_guest_wears_its_own_colours_hat_and_beard(root):
    guest = guests.collect(root, _episode(MYTAR, "mytar"))
    front = (root / guest.svg()).read_text(encoding="utf-8")
    stepan = (root / "art/drawn/bases/stepan.svg").read_text(encoding="utf-8")
    assert 'id="mytar"' in front and "<title>митар" in front
    assert guests.COLOURS[MYTAR["over"]][0] in front  # the apron is the guest's
    assert "#8a5a3a" not in front and "#2e3b3b" not in front  # none of Степан's cloth
    assert len(front) > len(stepan)  # a cap and a moustache over the head
    assert front.index("mouth-closed") > front.index(guests.HAIR["black"][0])  # tache below


def test_a_guest_has_a_face_of_its_own(root):
    """His word 2026-12-21: guests change faces; two guests of one build are not twins."""
    kum = MYTAR | {"key": "kum_ivan", "skin": "ruddy", "nose": "long", "brows": "bushy"}
    kum |= {"eyes": "big", "mark": "glasses", "hat": "none", "beard": "none"}
    a = guests.collect(root, _episode(MYTAR, "mytar"))
    b = guests.collect(root, _episode(kum, "kum_ivan"))
    stepan = (root / "art/drawn/bases/stepan.svg").read_text(encoding="utf-8")
    for view in ("front", "side"):
        fa = (root / a.svg(view)).read_text(encoding="utf-8")
        fb = (root / b.svg(view)).read_text(encoding="utf-8")
        head = [re.search(r'<g id="head".*?\n</g>', s, re.S).group(0) for s in (fa, fb)]
        assert head[0].replace("mytar", "") != head[1].replace("kum_ivan", "")
        assert guests.SKIN["tan"][0] in fa and guests.SKIN["ruddy"][0] in fb
        assert "#e8b88a" not in fa  # none of Степан's skin
        for s in (fa, fb):  # the rig still finds the face's moving parts
            for part in ("eyes-open", "eyes-closed", "mouth-closed", "mouth-open", "mouth-wide"):
                assert f'id="{part}"' in s
    assert "#e8b88a" in stepan
    assert heroes.problems(root, set(World.load(root).heroes), drawn=True) == []


@pytest.mark.parametrize("build", ["man", "woman"])
def test_every_face_part_draws_on_both_builds(root, build):
    for part in guests.FACE:
        for value in guests.CHOICES[part]:
            guest = guests._guest(PARASKA | {"build": build, part: value}, {}, "")
            for view in guests.VIEWS:
                svg = guests.guest_art.art(root, guest, view)
                ET.fromstring(svg)  # still well-formed


def test_a_guest_of_stepans_build_never_wears_his_goggles(root):
    """His word 2026-12-21 ("прибери"): the strap's ends showed at a guest's temples."""
    guest = guests.collect(root, _episode(MYTAR | {"hat": "none"}, "mytar"))
    for view in guests.VIEWS:
        svg = (root / guest.svg(view)).read_text(encoding="utf-8")
        head = re.search(r'<g id="head".*?\n</g>', svg, re.S).group(0)
        assert "#b08a3a" not in head and "#7da1a0" not in head
        assert "Q150 66" not in head and "Q150 92 181 80" not in head
    stepan = (root / "art/drawn/bases/stepan.svg").read_text(encoding="utf-8")
    assert "#7da1a0" in stepan  # Степан keeps his own


def test_a_jar_guest_from_before_faces_keeps_the_villagers_face(root):
    guests.collect(root, _episode(PARASKA, "paraska"))
    jar = yaml.safe_load((root / guests.JAR).read_text(encoding="utf-8"))
    for part in guests.FACE:
        del jar["guests"]["paraska"][part]
    (root / guests.JAR).write_text(yaml.safe_dump(jar, allow_unicode=True), encoding="utf-8")
    old = guests.load(root)["paraska"]
    assert {p: getattr(old, p) for p in guests.FACE} == guests.FACE_DEFAULT
    front = guests.guest_art.art(root, old, "front")
    odarka = (root / "art/drawn/heroes/odarka.svg").read_text(encoding="utf-8")
    face = re.search(r'<g id="eyes-open">.*?</g>', odarka, re.S).group(0)
    assert face in front


def test_the_guest_gets_a_voice_mix_no_one_has(root):
    guest = guests.collect(root, _episode(PARASKA, "paraska"))
    found = voices.load_voices(root)
    mix = found["paraska"].base.presets
    assert len(mix) == 2 and all(PITCH[p] >= 165 for p in mix)  # a woman's register
    others = [v.base.identity() for who, v in found.items() if who != "paraska"]
    assert found["paraska"].base.identity() not in others
    cast = yaml.safe_load((root / "characters/cast.yaml").read_text(encoding="utf-8"))
    own = {p for b in cast["bases"].values() for p in b.get("presets") or ()}
    assert not own & set(mix)  # never a preset of a hero's own base
    assert guest.voice["fx"] == {"pitch": -1, "hoarse": 0.25}
    second = guests.collect(root, _episode(MYTAR, "mytar"))
    assert second.voice["base"]["presets"] != guest.voice["base"]["presets"]


def test_a_guest_of_the_jar_comes_back_by_its_key(root):
    guests.collect(root, _episode(PARASKA, "paraska"))
    before = (root / guests.JAR).read_text(encoding="utf-8")
    world = World.load(root)
    back = _episode({"key": "paraska"}, "paraska")
    assert validate(back, world) == []
    assert validate(_episode(None, "paraska"), world) == []  # or only by its lines
    assert guests.collect(root, back).look == PARASKA["look"]
    assert (root / guests.JAR).read_text(encoding="utf-8") == before  # nothing drawn again
    assert "баба Параска (гість:" in beats.names(root)["paraska"]
    assert "`paraska`: баба Параска" in guests.prompt_block(root)


def test_a_new_guest_is_checked_and_may_take_its_villagers_poses():
    world = World.load(ROOT)
    ep = _episode(MYTAR, "mytar")
    ep["lines"][-1]["action"] = "shrug"
    assert validate(ep, world) == []  # Степан's poses, the guest's villager
    bad = _episode({k: v for k, v in MYTAR.items() if k != "look"} | {"hat": "crown"}, "mytar")
    errors = validate(bad, world)
    assert any("missing look" in e for e in errors)
    assert any("hat 'crown'" in e for e in errors)
    cast_hero = validate(_episode({"key": "stepan"}), world)
    assert any("'stepan' is a hero of the cast" in e for e in cast_hero)
    assert any("never speaks" in e for e in validate(_episode(MYTAR), world))


def test_two_guests_are_refused(root):
    guests.collect(root, _episode(PARASKA, "paraska"))
    world = World.load(root)
    errors = validate(_episode(MYTAR, "paraska", "mytar"), world)
    assert any("at most one guest per reel" in e for e in errors)
    assert any("one mapping" in e for e in validate(_episode([PARASKA, MYTAR], "paraska"), world))


def test_the_own_render_json_holds_no_guest(root):
    guests.collect(root, _episode(PARASKA, "paraska"))
    text = (root / heroes.RIG_DRAWN_JSON).read_text(encoding="utf-8")
    assert "paraska" not in text
    assert text == heroes.rig_json(heroes.load(root, drawn=True, guests=False))


def test_the_answer_schemas_offer_the_guest_choices():
    for name in ("script", "rework"):
        schema = json.loads((ROOT / f"prompts/{name}.schema.json").read_text(encoding="utf-8"))
        props = schema["properties"]["guest"]["properties"]
        assert {f: tuple(props[f]["enum"]) for f in guests.CHOICES} == guests.CHOICES
        assert props["key"]["pattern"] == guests.KEY.pattern


def test_the_sunday_episode_may_hold_the_weeks_guests(root):
    guests.collect(root, _episode(PARASKA, "paraska"))
    guests.collect(root, _episode(MYTAR, "mytar"))
    world = World.load(root)
    week = _episode(None, "paraska", "mytar")
    assert any("at most one guest" in e for e in validate(week, world))
    assert validate(week | {"format": "long"}, world) == []  # retold as released (T68)


def test_a_guest_not_in_the_jar_is_refused_on_disk(root):
    path = root / "episodes/030-paraska/episode.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump(_episode(PARASKA, "paraska"), allow_unicode=True), "utf-8")
    assert any("not in the jar" in e for e in validate_path(path, root))
    guests.collect(root, yaml.safe_load(path.read_text(encoding="utf-8")))
    assert validate_path(path, root) == []


def test_auditions_and_guests_never_share_a_pair(root):
    guest = guests.collect(root, _episode(PARASKA, "paraska"))
    pair = audition.pair_key(guest.voice["base"]["presets"])
    assert pair in audition.guest_pairs(root)
    offered = root / audition.WORK / "someone/audition.yaml"
    offered.parent.mkdir(parents=True)
    free = guests.mix_voice(root, "female", PITCH)["base"]["presets"]
    offered.write_text(yaml.safe_dump({"offered": [audition.pair_key(free)]}), "utf-8")
    assert guests.mix_voice(root, "female", PITCH)["base"]["presets"] != free


def test_odd_words_in_a_name_or_look_keep_the_svg_sound(root):
    odd = PARASKA | {"name": r"баба \g<1> Параска", "look": "стара --- у хустці <і> & все"}
    guest = guests.collect(root, _episode(odd, "paraska"))
    import xml.etree.ElementTree as ET

    for view in guests.VIEWS:
        ET.parse(root / guest.svg(view))  # valid XML, the comment holds no "--"
    assert r"баба \g&lt;1&gt; Параска" in (root / guest.svg()).read_text(encoding="utf-8")


def test_the_jar_commits_files_never_an_empty_folder(root):
    (root / guests.ART).mkdir(parents=True)
    assert guests.paths(root) == []
    guests.collect(root, _episode(PARASKA, "paraska"))
    assert {p.name for p in guests.paths(root)} == {
        "guests.yaml",
        "paraska.svg",
        "paraska-side.svg",
        "paraska-back.svg",
    }


def test_our_own_render_draws_the_guest_in_its_own_art(tmp_path):
    from hivewood import render
    from test_render import make_root

    jar = tmp_path / "jar"
    for rel in ("characters", "art/drawn"):
        shutil.copytree(ROOT / rel, jar / rel)
    guest = guests._guest(PARASKA, {"base": {"presets": ["Speaker_3", "Speaker_59"]}})
    guests.draw(jar, guest)
    guests.save(jar, {"paraska": guest})
    (tmp_path / "reel").mkdir()
    root, timeline = make_root(tmp_path / "reel")
    shutil.copytree(jar / "art/drawn/guests", root / "art/drawn/guests")
    shutil.copy(jar / guests.JAR, root / guests.JAR)
    timeline["lines"][1]["who"] = "paraska"
    props_path, public = render.stage(root, timeline)
    props = json.loads(props_path.read_text("utf-8"))
    assert props["heroes"]["paraska"] == {
        "name": "баба Параска",
        "art": "odarka",
        "svg": "guest-paraska.svg",
        "side": "guest-paraska-side.svg",
    }
    assert (
        (public / "guest-paraska-side.svg").read_text(encoding="utf-8").count('id="paraska-side"')
    )


def test_stepan_wears_his_coverall_and_guests_keep_the_old_base():
    """His word 2026-12-24: a grey coverall and a moustache, never again taken for Опанас."""
    for suffix in guests.SUFFIX.values():
        hero = (ROOT / f"art/drawn/heroes/stepan{suffix}.svg").read_text(encoding="utf-8")
        base = (ROOT / f"art/drawn/bases/stepan{suffix}.svg").read_text(encoding="utf-8")
        assert "#8a9096" in hero and "#f7f4ee" not in hero  # grey cloth, no white shirt
        assert "#8a5a3a" in base and "#f7f4ee" in base  # the guests' base keeps shirt and apron
    for view in ("", "-side"):
        hero = (ROOT / f"art/drawn/heroes/stepan{view}.svg").read_text(encoding="utf-8")
        assert "#5c4630" in hero  # the moustache
