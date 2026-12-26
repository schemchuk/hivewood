"""T98: his note never costs him the reel."""

import datetime as dt

import pytest
import yaml

from hivewood import builds, writers
from hivewood.cycle import BERLIN, CycleError, DailyCycle

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=BERLIN)
ID = "028-20261226"


class Store:
    def __init__(self):
        self.calls = []

    def all(self):
        return [{"episode": ID, "state": "rejected", "note_file": "note.txt"}]

    def __getattr__(self, name):
        return lambda *args: self.calls.append(name)


class Telegram:
    def __init__(self):
        self.sent = []

    def send_message(self, chat, text):
        self.sent.append(text)


class Bot:
    def __init__(self, root):
        self.root, self.owner_id = root, 1
        self.store, self.telegram, self.previews = Store(), Telegram(), []

    def preview(self, path):
        self.previews.append(path)


def setup(tmp_path, monkeypatch, *, picture=False, passes=True):
    episode = tmp_path / "episodes" / ID / "episode.yaml"
    episode.parent.mkdir(parents=True)
    episode.write_text(yaml.safe_dump({"date": NOW.date()}), "utf-8")
    (tmp_path / "note.txt").write_text("не видно Одарки", "utf-8")
    bot = Bot(tmp_path)
    cycle = DailyCycle(bot)
    rewritten, held = [], []

    def rework(brain, path, note):
        rewritten.append(note)
        path.write_text("new: text\n", "utf-8")

    monkeypatch.setattr(writers, "about_picture", lambda brain, note: picture)
    monkeypatch.setattr(writers, "rework", rework)
    monkeypatch.setattr(writers, "review", lambda brain, path: {"pass": passes})
    monkeypatch.setattr("hivewood.brain.Brain", lambda root: object())
    monkeypatch.setattr(cycle, "_build", lambda path, now: True)
    monkeypatch.setattr(cycle, "_commit", lambda paths, message: None)
    monkeypatch.setattr(builds, "failed", lambda bot, ep, why, blocked, now: held.append(why))
    return cycle, bot, episode, rewritten, held


def test_a_note_on_the_picture_keeps_every_word(tmp_path, monkeypatch):
    cycle, bot, episode, rewritten, _ = setup(tmp_path, monkeypatch, picture=True)
    before = episode.read_text("utf-8")
    cycle._rejections(NOW)
    assert rewritten == [] and episode.read_text("utf-8") == before
    assert bot.previews == [episode] and "drop" not in bot.store.calls


def test_a_rework_that_fails_review_brings_the_old_one_back(tmp_path, monkeypatch):
    cycle, bot, episode, _, _ = setup(tmp_path, monkeypatch, passes=False)
    before = episode.read_text("utf-8")
    cycle._rejections(NOW)
    assert episode.read_text("utf-8") == before
    assert bot.previews == [episode] and "drop" not in bot.store.calls


@pytest.mark.parametrize("picture", [True, False])
def test_a_failed_build_waits_for_him(tmp_path, monkeypatch, picture):
    cycle, bot, _, _, held = setup(tmp_path, monkeypatch, picture=picture)

    def broken(path, now):
        raise CycleError("output checks failed: frame rate")

    monkeypatch.setattr(cycle, "_build", broken)
    cycle._rejections(NOW)
    assert held == ["output checks failed: frame rate"]
    assert bot.previews == [] and "drop" not in bot.store.calls
