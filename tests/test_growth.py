import datetime as dt
import shutil
from pathlib import Path

import pytest
import yaml

from hivewood import growth, style, writers
from hivewood.cli import main
from hivewood.cycle import BERLIN, DailyCycle

REPO = Path(__file__).resolve().parent.parent
HEROES = {"opanas", "stepan", "odarka", "hryts", "chort", "hnidko"}
# The behaviour of 2026-12-04, before the levers moved into growth.yaml.
TODAY = {
    "release": {"time": "18:00"},
    "length": {"min_s": 10, "max_s": 30},
    "virality": {
        "weights": {"V1": 25, "V2": 15, "V3": 20, "V4": 10, "V5": 10, "V6": 10, "V7": 10},
        "bar": 70,
    },
    "heroes": {},
    "political": {"of_4": 3, "together": 0.5},  # his word 2026-12-04 (T30)
    "regulars": {"hryts": {"in": 4, "of": 6}},  # his word 2026-12-04 (T30)
    "cast": {
        "always": ["odarka"],
        "core": ["opanas", "stepan", "hryts"],
        "two_out_of_4": 1,
        "max_on_stage": 4,
    },
    "hashtags": 0,
    "briefs": dict.fromkeys(growth.BRIEFS, ""),
    "render": "assembly",  # T36
}


def changed(**parts):
    data = yaml.safe_load(yaml.safe_dump(TODAY))
    for key, value in parts.items():
        data[key] = value
    return data


def write(root: Path, data) -> None:
    (root / "growth.yaml").write_text(yaml.safe_dump(data, allow_unicode=True), "utf-8")


@pytest.fixture
def root(tmp_path):
    for part in ("characters", "scenes", "sounds", "episodes"):
        shutil.copytree(REPO / part, tmp_path / part)
    (tmp_path / "docs").mkdir()
    shutil.copy(REPO / "docs/virality-model.md", tmp_path / "docs/virality-model.md")
    write(tmp_path, TODAY)
    return tmp_path


# --- the file --------------------------------------------------------------------------


def test_repo_file_is_valid_and_names_every_lever():
    assert growth.check(REPO, HEROES) == []
    data = yaml.safe_load((REPO / "growth.yaml").read_text("utf-8"))
    assert set(data) == set(TODAY) and set(data["briefs"]) == set(growth.BRIEFS)


def test_today_values_add_nothing_to_the_prompts():
    levers = growth.Growth(
        release=dt.time(18), min_s=10, max_s=30, weights=TODAY["virality"]["weights"], bar=70
    )
    assert levers.ideas_note() == "" and levers.script_note() == ""


def test_today_values_show_the_model_as_written(root):
    text = (root / "docs/virality-model.md").read_text("utf-8")
    assert writers.model(root) == writers.section(text, "## 1.", "## 4.")


@pytest.mark.parametrize(
    ("parts", "problem"),
    [
        ({"release": {"time": "07:30"}}, "outside 09:00-22:00"),
        ({"release": {"time": "18.00"}}, "must be HH:MM"),
        ({"length": {"min_s": 5, "max_s": 30}}, "length.min_s must be"),
        ({"length": {"min_s": 30, "max_s": 20}}, "below length.max_s"),
        ({"length": {"min_s": 10, "max_s": 90}}, "length.max_s must be"),
        ({"virality": {"weights": TODAY["virality"]["weights"] | {"V2": 20}, "bar": 70}}, "105"),
        ({"virality": {"weights": TODAY["virality"]["weights"] | {"V1": 45}, "bar": 70}}, "0-40"),
        (
            {
                "virality": {
                    "weights": TODAY["virality"]["weights"] | {"V1": 0, "V2": 40},
                    "bar": 70,
                }
            },
            "V1 must be above 0",
        ),
        ({"virality": {"weights": TODAY["virality"]["weights"], "bar": 90}}, "60-85"),
        ({"heroes": {"pylyp": 2}}, "not in the cast"),
        ({"heroes": {"opanas": 11}}, "0-10"),
        ({"heroes": {"opanas": 0}}, "at least one weight"),
        ({"political": {"of_4": 5, "together": 0.5}}, "political.of_4"),
        ({"political": {"of_4": 3, "together": 2}}, "political.together"),
        ({"political": None}, "political.of_4"),
        ({"regulars": {"pylyp": {"in": 1, "of": 2}}}, "not in the cast"),
        ({"regulars": {"hryts": {"in": 7, "of": 6}}}, "regulars.hryts.in"),
        ({"regulars": {"hryts": {"in": 1, "of": 1}}}, "regulars.hryts.of"),
        ({"cast": {"always": ["pylyp"], "core": []}}, "cast.always.pylyp: not in the cast"),
        ({"cast": {"always": ["odarka"], "core": ["odarka"]}}, "both always and core"),
        ({"cast": {"always": [], "core": [], "two_out_of_4": 9}}, "cast.two_out_of_4"),
        ({"cast": {"always": [], "core": [], "max_on_stage": 9}}, "cast.max_on_stage"),
        ({"cast": {"always": ["odarka", "opanas"], "core": [], "max_on_stage": 4}}, "no room"),
        ({"hashtags": 6}, "hashtags must be"),
        ({"briefs": dict.fromkeys(growth.BRIEFS, "") | {"hook": "x" * 301}}, "at most 300"),
        ({"briefs": dict.fromkeys(growth.BRIEFS, "") | {"jokes": "смішніше"}}, "unknown brief"),
        ({"render": "blender"}, "render must be assembly or own"),
        ({"briefs": {"hook": ""}}, "briefs.topics is missing"),
        ({"speed": 2}, "unknown key"),
    ],
)
def test_out_of_range_values_are_named(parts, problem):
    found = growth.problems(changed(**parts), HEROES)
    assert any(problem in p for p in found), found


def test_out_of_range_value_fails_validate(root, capsys):
    episode = next(iter(sorted((root / "episodes").glob("*/episode.yaml"))))
    assert main(["validate", str(episode), "--root", str(root)]) == 0
    write(root, changed(virality={"weights": TODAY["virality"]["weights"], "bar": 95}))
    assert main(["validate", str(episode), "--root", str(root)]) == 1
    assert "growth.yaml: virality.bar must be" in capsys.readouterr().err


@pytest.mark.shipped_style
def test_todays_episodes_still_validate(root, monkeypatch):
    """Each episode validates in the style of its day: classic scenes before T49, the drawn
    ones after (014 is at `hata-golden-evening`). The drawn check reads the real art.
    One approved and still ahead of the releases has only the style that ships (T69): a new
    check that refuses an approved episode fails here, before the merge, not at 18:00 (017 and
    T64's shrug)."""
    (root / "art").symlink_to(REPO / "art")
    queue = yaml.safe_load((REPO / "queue.yaml").read_text("utf-8")) or {}
    episodes = sorted((root / "episodes").glob("*/episode.yaml"))
    assert episodes
    date = {e.parent.name: yaml.safe_load(e.read_text("utf-8")).get("date") for e in episodes}
    state = {i.get("episode"): i.get("state") for i in queue.get("items") or ()}
    last = max(date[e] for e, s in state.items() if s == "released")
    # approved and still ahead (the pilot 001 of 30.11 waits in the queue for no day)
    waiting = {e for e, s in state.items() if s == "approved" and date.get(e) and date[e] >= last}
    for episode in episodes:
        if main(["validate", str(episode), "--root", str(root)]) == 0:
            continue
        assert episode.parent.name not in waiting, f"{episode}: approved, fails today's style"
        with monkeypatch.context() as m:
            m.setattr(style, "STYLE_YAML", Path("characters/style.test-classic.yaml"))
            assert main(["validate", str(episode), "--root", str(root)]) == 0, episode


def test_load_refuses_a_bad_file(root):
    write(root, changed(hashtags=9))
    with pytest.raises(growth.GrowthError, match="hashtags"):
        growth.load(root)
    (root / "growth.yaml").unlink()
    with pytest.raises(growth.GrowthError, match="no such file"):
        growth.load(root)


# --- what a changed value changes ------------------------------------------------------


def test_changed_weights_and_bar_reach_the_model_and_the_score(root):
    weights = TODAY["virality"]["weights"] | {"V1": 30, "V2": 10}
    write(root, changed(virality={"weights": weights, "bar": 75}))
    text = writers.model(root)
    assert "| V1 | **Hook in 1-2 s** | 30 |" in text and "scores **75 or more**" in text
    weight, bar = writers.weights(root)
    assert weight["V1"] == 30 and bar == 75
    marks = {"V1": 2, "V2": 2, "V3": 2, "V4": 1, "V5": 2, "V6": 1, "V7": 1}
    answer = {
        "rules": [{"id": c, "ok": True, "why": "так"} for c in writers.RULES],
        "items": [{"id": k, "mark": m, "why": "так"} for k, m in marks.items()],
        "flow": {"mark": 1, "why": "так"},
    }
    # 30 + 10 + 20 + 5 + 10 + 5 + 5 = 85 >= 75
    assert writers.score(answer, weight, bar, [])["total"] == 85


def test_hero_lean_and_briefs_become_aims():
    levers = growth.Growth(
        release=dt.time(18),
        min_s=10,
        max_s=20,
        weights=TODAY["virality"]["weights"],
        bar=70,
        heroes={"opanas": 3, "odarka": 1},
        hashtags=2,
        briefs={"topics": "більше рибалки", "hook": "дивний предмет у кадрі"},
    )
    assert "opanas 75%, odarka 25%" in levers.ideas_note()
    assert "Topics: більше рибалки" in levers.ideas_note()
    note = levers.script_note()
    assert "Length: 10-20 seconds" in note and "up to 2 hashtags" in note
    assert "Hook: дивний предмет у кадрі" in note and "більше рибалки" not in note


def test_hashtags_are_counted_against_the_lever():
    assert growth.hashtag_problems("Кум знову рибалить. #село #гумор", 2) == []
    assert growth.hashtag_problems("Кум знову рибалить. #село #гумор #кум", 2)
    assert growth.hashtag_problems("Без тегів, номер #1 у селі", 0)  # #1 is a tag too


class Store:
    def get(self, _id):
        return None

    def all(self):
        return []


class Bot:
    def __init__(self, root):
        self.root = root
        self.store = Store()


def test_release_waits_for_the_time_in_growth(root, monkeypatch):
    write(root, changed(release={"time": "20:15"}))
    cycle = DailyCycle(Bot(root))
    released = []
    monkeypatch.setattr(cycle, "_rejections", lambda now: None)
    monkeypatch.setattr(cycle, "_monitor", lambda now: None)
    monkeypatch.setattr(cycle, "_write_episode", lambda now: None)
    monkeypatch.setattr(cycle, "_release", lambda now, at: released.append(at))
    cycle.tick(dt.datetime(2026, 12, 5, 18, 0, tzinfo=BERLIN))
    assert released == []
    cycle.tick(dt.datetime(2026, 12, 5, 20, 15, tzinfo=BERLIN))
    assert released == [dt.time(20, 15)]


def test_a_bad_file_stops_the_cycle_with_one_alert(root, monkeypatch):
    write(root, changed(release={"time": "03:00"}))
    cycle = DailyCycle(Bot(root))
    alerts = []
    monkeypatch.setattr(cycle, "_alert_once", lambda day, text: alerts.append(text))
    monkeypatch.setattr(cycle, "_rejections", lambda now: pytest.fail("cycle went on"))
    cycle.tick(dt.datetime(2026, 12, 5, 9, 0, tzinfo=dt.UTC))
    assert alerts == ["growth.yaml is not valid, run `hivewood validate`"]
