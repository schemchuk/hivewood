# ruff: noqa: F811 - pytest fixtures imported from test_writers
"""A week is one story (T67, spec F19): Monday plans it, each reel tells one moment of it."""

import datetime as dt

import pytest
import yaml

from hivewood import week, writers
from hivewood.cycle import BERLIN, DailyCycle
from hivewood.stats import DailyReport, format_report
from test_auto_rework import FAIL, Bot, StoreWithGet
from test_writers import IDEA, SNAPSHOT, brain, data, root, script_answer  # noqa: F401 - fixtures

MONDAY = dt.date(2026, 12, 21)  # 2026-W52
SIDES = [
    {"who": h, "wants": "щоб усі слухали", "hides": "що боїться"}
    for h in ("odarka", "hryts", "opanas", "stepan", "chort", "hnidko")
]
# Six casts of the week's moments (any heroes, at most 4 on the stage).
CASTS = [
    ["chort", "hnidko", "hryts", "odarka"],
    ["chort", "hryts", "odarka"],
    ["chort", "hnidko", "hryts", "odarka"],
    ["hryts", "odarka", "opanas"],
    ["chort", "odarka", "opanas", "stepan"],
    ["chort", "hnidko", "odarka", "opanas"],
]


SCENES = ["fence", "well", "river", "fence", "tavern", "fair"]


def week_answer(casts=CASTS, sides=SIDES, scenes=SCENES):
    return {
        "question": "Хто вкрав дзвін із церкви?",
        "heroes": sides,
        "moments": [
            {"title": f"Момент {n}", "what": "щось стається", "heroes": cast, "scene": scene}
            for n, (cast, scene) in enumerate(zip(casts, scenes, strict=True), start=1)
        ],
        "finale": "Дзвін весь час був у Гнідка в окулярах.",
    }


def planned(root, b):
    plan = week.plan(b, root / "research" / SNAPSHOT.name, MONDAY + dt.timedelta(days=2))
    week.save(root, plan)
    return plan


def test_a_week_has_a_question_heroes_with_sides_six_moments_and_a_finale(root, data):
    b, fake = brain(root, data, week_answer())
    plan = planned(root, b)
    assert plan["week"] == "2026-W52" and plan["monday"] == MONDAY
    assert plan["question"] and plan["finale"]
    assert all(h["wants"] and h["hides"] for h in plan["heroes"])
    assert [m["n"] for m in plan["moments"]] == [1, 2, 3, 4, 5, 6]
    assert plan["moments"][5]["day"] == MONDAY + dt.timedelta(days=5)  # Saturday
    assert (root / "episodes" / "week-2026-W52.yaml").is_file()
    assert week.load(root, MONDAY + dt.timedelta(days=6)) == plan  # Sunday reads the same week
    assert "joke-card-putin" in fake.stdins[0]  # planned from the research snapshot


def test_a_hero_without_a_side_or_unknown_goes_back(root, data):
    sides = [s for s in SIDES if s["who"] != "stepan"] + [SIDES[0] | {"who": "vasyl"}]
    b, fake = brain(root, data, week_answer(sides=sides), week_answer())
    planned(root, b)
    assert "heroes: unknown hero 'vasyl'" in fake.stdins[1]
    assert "moment 5: stepan has no side" in fake.stdins[1]


def test_a_week_of_any_heroes_passes_and_a_crowded_moment_goes_back(root, data):
    """His word 2026-12-23 (F37): no mix of who; only the stage holds at most 4."""
    plain = [["hryts", "odarka", "opanas"]] * 6  # before: the mix wanted politics most days
    b, fake = brain(root, data, week_answer(casts=plain))
    planned(root, b)
    assert len(fake.stdins) == 1 and "Who appears is the story's choice" in fake.stdins[0]
    crowd = [["chort", "hnidko", "hryts", "odarka", "opanas"]] + plain[1:]
    b, fake = brain(root, data, week_answer(casts=crowd), week_answer())
    planned(root, b)
    assert "moment 1: 5 heroes, at most 4 on the stage" in fake.stdins[1]
    assert "moment 2:" not in fake.stdins[1]


def test_the_week_spreads_its_days_over_places(root, data):
    """T84: a moment is not at the place of either of the two days before it, nor Monday at
    the place of the last two episodes made."""
    path = root / "episodes" / "001-x" / "episode.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump({"id": "001-x", "scene": "tavern"}), "utf-8")
    bad = ["tavern", "well", "well", "fence", "nowhere", "fair"]
    b, fake = brain(root, data, week_answer(scenes=bad), week_answer())
    planned(root, b)
    assert "`tavern`. Monday's moment takes another place" in fake.stdins[0]
    said = fake.stdins[1]
    assert "moment 1: tavern is the place of one of the two days before" in said
    assert "moment 3: well is the place" in said
    assert "moment 5: unknown scene 'nowhere'" in said
    assert "moment 4:" not in said and "moment 2:" not in said


def test_the_ideas_job_gets_the_days_moment_and_the_script_names_it(root, data):
    b, _ = brain(root, data, week_answer())
    planned(root, b)
    monday = week.today(root, MONDAY)
    assert monday.n == 1
    idea = IDEA | {"heroes": CASTS[0], "political": True}
    b, fake = brain(root, data, {"ideas": [idea] * 3})
    found = writers.ideas(b, root / "research" / SNAPSHOT.name, monday)
    assert "Today's moment is 1 of 6: Момент 1" in fake.stdins[0]
    assert "Хто вкрав дзвін" in fake.stdins[0] and "finale is kept for Sunday" in fake.stdins[0]
    assert "Дзвін весь час" not in fake.stdins[0]  # the finale stays out of the reels
    assert all(i["week"] == "2026-W52" and i["moment"] == 1 for i in found)

    lines = [
        {"who": "hryts", "ua": "Хто дзвін узяв? Признавайтеся, поки не смеркло!"},
        {"who": "chort", "ua": "Не я, слово честі. Я тієї ночі з печі не злазив."},
        {"who": "hnidko", "ua": "Не кажи гоп.", "flavour": "folk:01S0000000000000000000000S"},
        {"who": "odarka", "ua": "А корову хто доїтиме?", "flavour": "his"},
    ]
    b, _ = brain(root, data, script_answer(lines=lines, political=True))
    path = writers.script(b, found[0], "001-dzvin", MONDAY)
    episode = yaml.safe_load(path.read_text("utf-8"))
    assert episode["week"] == "2026-W52" and episode["moment"] == 1
    b, _ = brain(root, data, script_answer(lines=lines, political=True, title="Інша назва"))
    writers.rework(b, path, "коротше")
    assert yaml.safe_load(path.read_text("utf-8"))["moment"] == 1  # a rework keeps it


def test_no_plan_or_sunday_has_no_moment(root, data):
    assert week.today(root, MONDAY) is None
    b, _ = brain(root, data, week_answer())
    planned(root, b)
    assert week.today(root, MONDAY + dt.timedelta(days=6)) is None
    assert week.moment_of(MONDAY + dt.timedelta(days=6)) is None


def test_a_reel_that_drops_the_plan_is_noted(root, data):
    b, _ = brain(root, data, week_answer())
    planned(root, b)
    week.told(root, MONDAY, 1, "020-20261221")
    week.told(root, MONDAY, 2, "021-20261222")
    # Tuesday's reel was dropped, Wednesday had none; Thursday notes both, keeps Monday.
    changed = week.settle(root, MONDAY + dt.timedelta(days=3), {"021-20261222": "dropped"})
    assert changed is not None
    plan = week.load(root, MONDAY)
    assert [m.get("left") for m in plan["moments"][:4]] == [
        None,
        "021-20261222 was dropped",
        "no reel told it",
        None,
    ]
    assert week.settle(root, MONDAY + dt.timedelta(days=3), {}) is None  # nothing new
    assert "(left out)" in week.today(root, MONDAY + dt.timedelta(days=3)).note()


def test_the_daily_report_names_the_week_and_the_moment(root, data):
    assert week.report_line(root, MONDAY) is None
    b, _ = brain(root, data, week_answer())
    planned(root, b)
    line = week.report_line(root, MONDAY + dt.timedelta(days=2))
    assert line == "🧵 тиждень: Хто вкрав дзвін із церкви?, момент 3 з 6"
    assert "фінал" in week.report_line(root, MONDAY + dt.timedelta(days=6))
    report = DailyReport(MONDAY, [], [], None, None, story=line)
    assert line in format_report(report)


# --- the cycle ----------------------------------------------------------------------------


def cycle_on(root, monkeypatch, day, plan_answer, verdicts):
    (root / "episodes").mkdir(exist_ok=True)
    snap = root / "research" / f"{day.isoformat()}.yaml"
    snap.write_text((root / "research" / SNAPSHOT.name).read_text("utf-8"), "utf-8")
    bot = Bot(root)
    bot.store = StoreWithGet()
    cycle = DailyCycle(bot)
    calls, commits = {"ideas": [], "plans": 0}, []

    def plan(brain, snapshot, d):
        calls["plans"] += 1
        if isinstance(plan_answer, Exception):
            raise plan_answer
        return plan_answer | {"week": week.week_id(d), "monday": week.monday(d)}

    def ideas(brain, snapshot, moment=None):
        calls["ideas"].append(moment)
        tag = moment.tag() if moment else {}
        return [{"title": "a"} | tag, {"title": "b"} | tag]

    def script(brain, idea, ep_id, d):
        path = root / "episodes" / ep_id / "episode.yaml"
        path.parent.mkdir()
        path.write_text(yaml.safe_dump({"id": ep_id, "date": d}), "utf-8")
        return path

    def review(brain, path):
        verdict = verdicts.pop(0)
        (path.parent / "review.yaml").write_text(yaml.safe_dump(verdict), "utf-8")
        return verdict

    monkeypatch.setattr(cycle, "_commit", lambda paths, msg: commits.append(msg))
    monkeypatch.setattr(week, "plan", plan)
    monkeypatch.setattr(writers, "ideas", ideas)
    monkeypatch.setattr(writers, "script", script)
    monkeypatch.setattr(writers, "review", review)
    monkeypatch.setattr(writers, "rework", lambda brain, path, note: path)
    monkeypatch.setattr("hivewood.brain.Brain", lambda root: object())
    now = dt.datetime.combine(day, dt.time(9), BERLIN)
    return cycle, now, calls, commits


def stored_plan():
    moments = [
        {"n": n, "day": MONDAY + dt.timedelta(days=n - 1)} | m
        for n, m in enumerate(week_answer()["moments"], start=1)
    ]
    return week_answer() | {"moments": moments}


def test_monday_plans_the_week_and_the_reel_tells_moment_one(root, monkeypatch):
    cycle, now, calls, commits = cycle_on(
        root, monkeypatch, MONDAY, stored_plan(), [{"pass": True}]
    )
    kept = cycle._write_episode(now)
    assert calls["plans"] == 1 and calls["ideas"][0].n == 1
    assert "week 2026-W52" in commits and "week 2026-W52 moment 1" in commits
    assert week.load(root, MONDAY)["moments"][0]["episode"] == kept.parent.name


def test_a_later_idea_of_the_day_takes_over_the_moment(root, monkeypatch):
    verdicts = [FAIL] * 3 + [{"pass": True}]
    cycle, now, _, _ = cycle_on(root, monkeypatch, MONDAY, stored_plan(), verdicts)
    kept = cycle._write_episode(now)
    assert week.load(root, MONDAY)["moments"][0]["episode"] == kept.parent.name == "002-20261221"


def test_a_failed_plan_leaves_the_day_alone(root, monkeypatch):
    cycle, now, calls, _ = cycle_on(root, monkeypatch, MONDAY, RuntimeError("no"), [{"pass": True}])
    assert cycle._write_episode(now) is not None
    assert calls["ideas"] == [None]


def test_a_plan_that_fails_once_is_asked_again_at_once(root, monkeypatch):
    cycle, now, calls, _ = cycle_on(root, monkeypatch, MONDAY, stored_plan(), [{"pass": True}])
    good, tries = week.plan, []

    def flaky(brain, snapshot, d):
        tries.append(d)
        if len(tries) == 1:
            raise RuntimeError("no answer")
        return good(brain, snapshot, d)

    monkeypatch.setattr(week, "plan", flaky)
    cycle._write_episode(now)
    assert len(tries) == 2 and calls["ideas"][0].n == 1


@pytest.mark.parametrize("days", [1, 2])
def test_a_week_without_a_plan_is_planned_until_wednesday(root, monkeypatch, days):
    day = MONDAY + dt.timedelta(days=days)
    cycle, now, calls, _ = cycle_on(root, monkeypatch, day, stored_plan(), [{"pass": True}])
    cycle._write_episode(now)
    assert calls["plans"] == 1 and calls["ideas"][0].n == days + 1
    moments = week.load(root, day)["moments"]
    assert [bool(m.get("left")) for m in moments[: days + 1]] == [True] * days + [False]


@pytest.mark.parametrize(("days", "told"), [(0, 0), (1, 0), (2, 1)])
def test_he_is_told_when_the_week_stays_without_a_plan(root, monkeypatch, days, told):
    day = MONDAY + dt.timedelta(days=days)
    cycle, now, calls, _ = cycle_on(root, monkeypatch, day, RuntimeError("no"), [{"pass": True}])
    cycle._write_episode(now)
    assert calls["plans"] == 2 and calls["ideas"] == [None]
    assert len(cycle.bot.telegram.sent) == told


@pytest.mark.parametrize("days", [3, 6])
def test_no_plan_is_made_after_wednesday(root, monkeypatch, days):
    day = MONDAY + dt.timedelta(days=days)
    cycle, now, calls, _ = cycle_on(root, monkeypatch, day, stored_plan(), [{"pass": True}])
    cycle._write_episode(now)
    assert calls["plans"] == 0 and calls["ideas"] == [None]
