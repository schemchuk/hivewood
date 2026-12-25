import copy
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from hivewood.cli import main
from hivewood.episode import World, validate, validate_path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "episodes" / "000-sample"


@pytest.fixture(scope="module")
def world() -> World:
    return World.load(ROOT)


@pytest.fixture(scope="module")
def cast_only(world) -> World:
    """The world without the jar's guests (T81), whose number grows with the show."""
    return replace(world, heroes=world.heroes - world.guests, guests=frozenset())


@pytest.fixture
def episode() -> dict:
    return copy.deepcopy(yaml.safe_load((SAMPLE / "episode.yaml").read_text(encoding="utf-8")))


def test_world_has_the_eleven_heroes_of_spec_3_2(world):
    six = {"opanas", "stepan", "odarka", "hryts", "chort", "hnidko"}
    assert world.heroes - world.guests == six | {
        "pylyp",
        "bzynka",
        "medunko",
        "siryi",
        "koliuchka",
    }  # T80


def test_sample_episode_is_valid(world, episode):
    assert validate(episode, world) == []


def test_sample_validates_from_disk():
    assert validate_path(SAMPLE, ROOT) == []


def test_unknown_hero(cast_only, episode):
    episode["lines"][0]["who"] = "vasyl"
    assert validate(episode, cast_only) == [
        "line 1: unknown hero 'vasyl' (known: bzynka, chort, hnidko, hryts, koliuchka, medunko,"
        " odarka, opanas, pylyp, siryi, stepan)"
    ]


def test_unknown_pose(world, episode):
    episode["lines"][1]["action"] = "dance"
    [error] = validate(episode, world)
    assert error.startswith("line 2: unknown pose 'dance'")


def test_any_sound_in_english_words_is_an_sfx(world, episode):  # T76
    episode["lines"][0]["sfx"] = "a crayfish whistles on a hill"
    assert validate(episode, world) == []


@pytest.mark.parametrize("sfx", ["свист", "", 5, "x" * 61])
def test_an_sfx_with_no_english_words_or_too_long_is_refused(world, episode, sfx):
    episode["lines"][0]["sfx"] = sfx
    [error] = validate(episode, world)
    assert error.startswith("line 1: sfx") and "English" in error


def test_unknown_scene(world, episode):
    episode["scene"] = "moon"
    [error] = validate(episode, world)
    assert error.startswith("scene: unknown scene 'moon'")


@pytest.mark.parametrize("text", ["", "   ", None])
def test_empty_line(world, episode, text):
    episode["lines"][2]["ua"] = text
    assert validate(episode, world) == ["line 3: empty line, ua has no text"]


@pytest.mark.parametrize("field", ["hook", "loop"])
def test_missing_hook_or_loop(world, episode, field):
    del episode[field]
    assert validate(episode, world) == [f"{field}: missing or empty"]


def test_no_lines(world, episode):
    episode["lines"] = []
    assert validate(episode, world) == ["lines: the episode has no lines"]


def test_bad_id(world, episode):
    episode["id"] = "sample"
    assert validate(episode, world) == ["id: 'sample' must look like 001-short-slug"]


def test_political_must_be_bool(world, episode):
    episode["political"] = "yes"
    assert validate(episode, world) == ["political: must be true or false"]


def test_negative_pause(world, episode):
    episode["lines"][0]["pause"] = -1
    assert validate(episode, world) == ["line 1: pause must be a number of seconds >= 0"]


def test_unknown_line_field(world, episode):
    episode["lines"][0]["de"] = "Hallo"
    assert validate(episode, world) == ["line 1: unknown fields de"]


def test_all_errors_are_reported_together(world, episode):
    del episode["hook"]
    episode["scene"] = "moon"
    episode["lines"][0]["who"] = "vasyl"
    assert len(validate(episode, world)) == 3


def test_cli_ok(capsys):
    assert main(["validate", str(SAMPLE), "--root", str(ROOT)]) == 0
    assert "ok" in capsys.readouterr().out


def test_cli_reports_errors(tmp_path, episode, capsys):
    episode["scene"] = "moon"
    bad = tmp_path / "001-bad"
    bad.mkdir()
    (bad / "episode.yaml").write_text(yaml.safe_dump(episode, allow_unicode=True), "utf-8")
    assert main(["validate", str(bad), "--root", str(ROOT)]) == 1
    assert "unknown scene 'moon'" in capsys.readouterr().err


def test_cli_missing_file(tmp_path, capsys):
    assert main(["validate", str(tmp_path / "nope.yaml"), "--root", str(ROOT)]) == 1
    assert "no such file" in capsys.readouterr().err


def test_non_text_keys_do_not_crash(world, episode):
    episode["scene"] = ["fence"]
    episode["lines"][0]["who"] = {"x": 1}
    episode["lines"][0]["action"] = ["point"]
    assert len(validate(episode, world)) == 3


def test_a_hero_comes_in_on_his_first_line(world, episode):
    episode["lines"][1]["enter"] = True
    episode["lines"][3]["exit"] = True
    assert validate(episode, world) == []


def test_comings_and_goings_sit_on_the_first_and_last_line(world, episode):
    episode["lines"].append({**episode["lines"][0], "enter": True})
    episode["lines"][0]["exit"] = True
    errors = validate(episode, world)
    assert any("enter goes on opanas's first line" in e for e in errors)
    assert any("exit goes on opanas's last line" in e for e in errors)


@pytest.mark.parametrize("key", ["enter", "exit"])
def test_never_all_in_step(world, episode, key):
    for line in episode["lines"]:
        line[key] = True
    assert any("not every hero" in e for e in validate(episode, world))


def test_enter_must_be_true_or_false(world, episode):
    episode["lines"][0]["enter"] = "yes"
    assert "line 1: enter must be true or false" in validate(episode, world)


# --- the narrator (T78, spec F32) -------------------------------------------------------

from hivewood.episode import NARRATOR, narration  # noqa: E402


def narrated(episode: dict, *middle: int) -> dict:
    """The episode with the narrator's first and last lines, and bridges after `middle`."""
    ep = copy.deepcopy(episode)
    lines = [{"who": NARRATOR, "ua": "Опанас біля тину, а риба не клює."}]
    for n, line in enumerate(ep["lines"]):
        lines.append(line)
        if n in middle:
            lines.append({"who": NARRATOR, "ua": "Минула година."})
    ep["lines"] = lines + [{"who": NARRATOR, "ua": "Так і рибалять досі."}]
    return ep


def test_the_cast_has_the_narrator_role(world):
    assert world.narrator
    assert NARRATOR not in world.heroes  # heard, never drawn


def test_a_narrated_episode_is_valid(world, episode):
    ep = narrated(episode, 0)
    assert validate(ep, world) == []
    assert narration(ep["lines"]) == []


def test_the_narrator_opens_and_closes_the_reel(episode):
    problems = narration(episode["lines"])
    assert any(p.startswith("line 1:") for p in problems)
    assert any("closes" in p for p in problems)


def test_the_narrator_speaks_as_much_as_the_story_needs(world, episode):
    """His word 2026-12-25 (T88): no limit on the number or length of his lines."""
    ep = narrated(episode, 0, 1, 2)
    ep["lines"].insert(2, {"who": NARRATOR, "ua": "А тим часом на пасіці..."})
    ep["lines"][-1]["ua"] = (
        "Так і рибалять досі: Опанас чекає на рибу, риба чекає на Опанаса, "
        "а Одарка давно вже купила карасів на базарі і мовчить."
    )
    assert narration(ep["lines"]) == []
    assert validate(ep, world) == []


def test_the_narrator_takes_no_pose_and_never_walks(world, episode):
    ep = narrated(episode)
    ep["lines"][0] |= {"action": "talking", "enter": True}
    errors = validate(ep, world)
    assert any("off screen, no action, enter" in e for e in errors)


def test_the_narrator_is_not_counted_among_who_comes_and_goes(world, episode):
    ep = narrated(episode)
    assert validate(ep, world) == []  # the heroes' own comings and goings are unchanged
