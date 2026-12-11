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
    assert "слот порожній" in bot.telegram.sent[0]
