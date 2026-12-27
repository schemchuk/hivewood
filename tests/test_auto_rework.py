"""A failed script review is reworked from its own findings before the slot is dropped."""

from pathlib import Path

import yaml

from hivewood import writers
from hivewood.cycle import AUTO_REWORKS, DailyCycle

FAIL = {
    "pass": False,
    "total": 65,
    "bar": 70,
    "weakest": ["V1"],
    "rules": [{"id": "C2", "ok": False, "why": "груба лексика"}],
    "items": [{"id": "V1", "mark": 1, "why": "рекламна перша репліка"}],
    "flow": {"mark": 1, "why": "стик 4→5"},
}


class Store:
    def __init__(self):
        self.dropped = []

    def record_dropped(self, episode_id):
        self.dropped.append(episode_id)


class Telegram:
    def __init__(self):
        self.sent = []

    def send_message(self, chat, text):
        self.sent.append(text)


class Bot:
    def __init__(self, root: Path):
        self.root = root
        self.owner_id = 1
        self.store = Store()
        self.telegram = Telegram()


def setup(tmp_path, monkeypatch, verdicts):
    episode = tmp_path / "episodes" / "012-x" / "episode.yaml"
    episode.parent.mkdir(parents=True)
    episode.write_text("id: 012-x\n", "utf-8")
    (episode.parent / "review.yaml").write_text(yaml.safe_dump(FAIL), "utf-8")
    bot = Bot(tmp_path)
    cycle = DailyCycle(bot)
    notes, committed = [], []
    monkeypatch.setattr(cycle, "_commit", lambda paths, msg: committed.append(msg))
    monkeypatch.setattr(writers, "rework", lambda brain, path, note: notes.append(note))
    monkeypatch.setattr(writers, "review", lambda brain, path: verdicts.pop(0))
    monkeypatch.setattr("hivewood.brain.Brain", lambda root: object())
    return cycle, bot, episode, notes, committed


def test_a_rework_that_passes_keeps_the_slot(tmp_path, monkeypatch):
    cycle, bot, episode, notes, committed = setup(tmp_path, monkeypatch, [{"pass": True}])
    assert cycle._assess_episode(episode) == episode
    assert len(notes) == 1
    assert "V1" in notes[0] and "рекламна" in notes[0] and "C2" in notes[0]
    assert bot.store.dropped == [] and bot.telegram.sent == []
    assert committed == ["episode 012-x"]


def test_the_slot_is_dropped_after_the_reworks_fail(tmp_path, monkeypatch):
    cycle, bot, episode, notes, _ = setup(tmp_path, monkeypatch, [FAIL] * AUTO_REWORKS)
    assert cycle._assess_episode(episode) is None
    assert len(notes) == AUTO_REWORKS
    assert bot.store.dropped == ["012-x"]
    assert "наступну ідею" in bot.telegram.sent[0]


def test_the_note_names_a_weak_short_version():  # T100
    weak = FAIL | {"short": {"mark": 0, "why": "нема розв'язки"}}
    assert "The short version" in DailyCycle._review_note(weak)
    assert "нема розв'язки" in DailyCycle._review_note(weak)
    assert "short version" not in DailyCycle._review_note(FAIL)


# --- the next idea takes the slot ---------------------------------------------------------


import datetime as dt  # noqa: E402

import pytest  # noqa: E402

from hivewood.cycle import BERLIN, CycleError  # noqa: E402


class StoreWithGet(Store):
    def __init__(self):
        super().__init__()
        self.items = {}

    def get(self, episode_id):
        return {"state": "dropped"} if episode_id in self.dropped else None

    def all(self):
        return []


def day_setup(tmp_path, monkeypatch, ideas, verdicts):
    (tmp_path / "episodes").mkdir()
    (tmp_path / "research").mkdir()
    (tmp_path / "ideas").mkdir()
    (tmp_path / "research" / "2026-12-11.yaml").write_text("x: 1\n", "utf-8")
    (tmp_path / "ideas" / "2026-12-11.yaml").write_text(
        yaml.safe_dump(ideas, allow_unicode=True), "utf-8"
    )
    bot = Bot(tmp_path)
    bot.store = StoreWithGet()
    cycle = DailyCycle(bot)
    written = []

    def script(brain, idea, ep_id, date):
        path = tmp_path / "episodes" / ep_id / "episode.yaml"
        path.parent.mkdir()
        path.write_text(yaml.safe_dump({"id": ep_id, "date": date}), "utf-8")
        written.append((ep_id, idea["title"]))
        return path

    def review(brain, path):
        verdict = verdicts.pop(0)
        (path.parent / "review.yaml").write_text(yaml.safe_dump(verdict), "utf-8")
        return verdict

    monkeypatch.setattr(cycle, "_commit", lambda paths, msg: None)
    monkeypatch.setattr(writers, "script", script)
    monkeypatch.setattr(writers, "review", review)
    monkeypatch.setattr(writers, "rework", lambda brain, path, note: path)
    monkeypatch.setattr("hivewood.brain.Brain", lambda root: object())
    return cycle, bot, written


NOW = dt.datetime(2026, 12, 11, 9, 0, tzinfo=BERLIN)


def test_a_dropped_idea_gives_the_slot_to_the_next(tmp_path, monkeypatch):
    ideas = [{"title": "a"}, {"title": "b"}, {"title": "c"}]
    verdicts = [FAIL] * (1 + AUTO_REWORKS) + [{"pass": True}]
    cycle, bot, written = day_setup(tmp_path, monkeypatch, ideas, verdicts)
    kept = cycle._write_episode(NOW)
    assert kept.parent.name == "002-20261211"
    assert written == [("001-20261211", "a"), ("002-20261211", "b")]
    assert bot.store.dropped == ["001-20261211"]
    # the next tick sees the live episode and writes nothing more
    assert cycle._write_episode(NOW).parent.name == "002-20261211"
    assert len(written) == 2


def test_a_restart_after_a_drop_continues_with_the_next_idea(tmp_path, monkeypatch):
    ideas = [{"title": "a"}, {"title": "b"}]
    cycle, bot, written = day_setup(tmp_path, monkeypatch, ideas, [{"pass": True}])
    old = tmp_path / "episodes" / "001-20261211" / "episode.yaml"
    old.parent.mkdir()
    old.write_text(yaml.safe_dump({"id": "001-20261211", "date": dt.date(2026, 12, 11)}), "utf-8")
    bot.store.dropped.append("001-20261211")
    assert cycle._write_episode(NOW).parent.name == "002-20261211"
    assert written == [("002-20261211", "b")]


def test_every_idea_failing_is_one_alert_not_a_loop(tmp_path, monkeypatch):
    ideas = [{"title": "a"}, {"title": "b"}]
    cycle, bot, written = day_setup(tmp_path, monkeypatch, ideas, [FAIL] * (2 * (1 + AUTO_REWORKS)))
    with pytest.raises(CycleError, match="slot is empty"):
        cycle._write_episode(NOW)
    with pytest.raises(CycleError):
        cycle._write_episode(NOW)
    assert len(written) == 2
