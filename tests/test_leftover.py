"""T103: new melodies only from the credits the sounds will not need, at the month's end."""

import datetime as dt
import json

import pytest

from hivewood import leftover, melodies
from test_assets import make_root
from test_eleven import Quota, sidecar, tone

END = dt.datetime(2027, 1, 10, 7, tzinfo=dt.UTC)
NOW = END - dt.timedelta(days=2)


@pytest.fixture
def root(tmp_path, monkeypatch):
    """Four usual melodies, a week of sounds at 100 credits a day, 9 minutes of music made."""
    root = make_root(tmp_path / "hivewood", monkeypatch)
    for n in range(1, 5):
        spend(root / melodies.BANK / f"playful-{n}.wav", "music", 0, 20)
    for day in range(1, 8):
        spend(root / f"generated/sfx/s{day}.wav", "sound", 100, day - 0.5)
    spend(root / "out/030-20261227/generated/music/bed.wav", "music", 6750, 12, minutes=9)
    monkeypatch.setenv(leftover.QUOTA_ENV, str(tmp_path / "quota.json"))
    quota(root)
    return root


def spend(wav, kind, credits, days_ago, minutes=0.0):
    tone(wav, 0.1)
    side = sidecar(wav, kind, credits)
    doc = json.loads(side.read_text("utf-8"))
    doc["date"] = (NOW - dt.timedelta(days=days_ago)).isoformat()
    doc["parameters"] = {"length_ms": minutes * 60000}
    side.write_text(json.dumps(doc), "utf-8")


def quota(root, left=5000.0, account=20000.0):
    other = root.parent / "history-en"
    doc = {
        "updated": (NOW - dt.timedelta(hours=1)).isoformat(),
        "period_start": (END - dt.timedelta(days=31)).isoformat(),
        "period_end": END.isoformat(),
        "account_left": account,
        "projects": {
            "history-en": {"root": str(other), "left": 9000.0},
            "hivewood": {"root": str(root), "left": left},
        },
    }
    (root.parent / "quota.json").write_text(json.dumps(doc), "utf-8")


def ask(root, now=NOW):
    folder = root / "out" / "040-20270108"
    folder.mkdir(parents=True, exist_ok=True)
    engine = Quota(left=9000)
    made = leftover.top_up(engine, root, folder / "plan.json", folder / "assets.yaml", now)
    assert len(engine.calls) == (1 if made else 0)
    return made


def test_a_melody_of_a_new_mood_is_made_from_the_credits_left(root):
    assert ask(root) == "uneasy-1"
    assert "uneasy-1" in {m.id for m in melodies.bank(root)}


@pytest.mark.parametrize("days", [-1, 3.5, 20])
def test_only_in_the_last_days_of_the_credits_month(root, days):
    assert ask(root, END - dt.timedelta(days=days)) == ""


def test_the_sounds_to_come_go_first(root):
    need = 30 * leftover.RATE  # the fixture's longest reel is 30 s; two days of sounds are 200
    quota(root, left=200 + need - 1)
    assert ask(root) == ""
    quota(root, left=200 + need)
    assert ask(root) == "uneasy-1"


def test_what_was_spent_after_the_count_is_taken_off(root):
    quota(root, left=600)
    spend(root / "generated/sfx/today.wav", "sound", 100, 0.01)
    assert ask(root) == ""


def test_the_plan_allows_17_minutes_of_new_music_for_the_whole_account(root):
    bed = root.parent / "history-en/episodes/ep002/generated/music/bed.wav"
    spend(bed, "music", 6000, 5, minutes=8)
    assert ask(root) == ""


def test_one_a_day(root):
    spend(root / "out/040-20270108/generated/music/tender-1.wav", "music", 900, 0, minutes=1)
    assert ask(root) == ""


def test_each_mood_in_its_turn_and_no_more_than_the_usual(root):
    assert leftover.next_mood(root)[0] == "uneasy"
    for mood in ("uneasy", "tender", "festive"):
        assert leftover.next_mood(root)[0] == mood
        spend(root / melodies.BANK / f"{mood}-1.wav", "music", 0, 1)
    for mood in ("uneasy", "tender", "festive"):
        for n in range(2, 5):
            spend(root / melodies.BANK / f"{mood}-{n}.wav", "music", 0, 1)
    assert leftover.next_mood(root) is None


def test_no_quota_file_no_call(root):
    (root.parent / "quota.json").unlink()
    assert ask(root) == ""


def test_a_script_picks_a_mood_only_when_there_is_one(root):
    assert melodies.prompt_block(root) == ""
    assert melodies.pick(root, "040-20270108", "tender").mood == "playful"  # none made: the usual
    spend(root / melodies.BANK / "tender-1.wav", "music", 0, 1)
    block = melodies.prompt_block(root)
    assert "- `tender`:" in block and "uneasy" not in block
    assert melodies.pick(root, "040-20270108", "tender").id == "tender-1"
    assert melodies.pick(root, "040-20270108").id == "playful-1"  # not asked for: never tender
