"""The short version of a reel for YouTube (T100, spec F10)."""

import pytest

from hivewood import short


def episode(numbers):
    who = ["narrator", "opanas", "stepan", "odarka", "narrator"]
    return {"lines": [{"who": w, "ua": f"Рядок {n}."} for n, w in enumerate(who, 1)]} | (
        {} if numbers is None else {"short": numbers}
    )


@pytest.mark.parametrize("numbers", [None, [1, 2, 4, 5], [1, 2, 3, 4, 5]])
def test_a_whole_short_version_passes(numbers):
    assert short.problems(episode(numbers)) == []


@pytest.mark.parametrize(
    ("numbers", "why"),
    [
        ([], "line numbers from 1 to 5"),
        ("1-5", "line numbers from 1 to 5"),
        ([1, 3, 2, 5], "line numbers from 1 to 5"),
        ([1, 2, 2, 5], "line numbers from 1 to 5"),
        ([0, 2, 5], "line numbers from 1 to 5"),
        ([1, 2, 3, 6], "line numbers from 1 to 5"),
        ([1, True, 5], "line numbers from 1 to 5"),
        ([2, 3, 5], "the hook"),
        ([1, 2, 3], "the payoff"),
        ([1, 2, 5], "at least 2 lines of the heroes"),
    ],
)
def test_a_broken_one_is_named(numbers, why):
    assert why in " ".join(short.problems(episode(numbers)))


def test_flags_become_numbers():
    lines = [{"who": "a", "ua": "x", "short": True}, {"who": "b", "ua": "y", "short": False}]
    got = short.numbered({"title": "t", "lines": lines})
    assert got == {
        "title": "t",
        "short": [1],
        "lines": [{"who": "a", "ua": "x"}, {"who": "b", "ua": "y"}],
    }
    assert "short" not in short.numbered({"lines": [{"who": "a", "ua": "x"}]})


def test_reels_that_are_short_themselves_need_none():
    assert short.needed(62) and not short.needed(10)
