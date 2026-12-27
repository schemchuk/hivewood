"""The daily report as conclusions (T101): from `stats/` files, no network."""

import json

from hivewood import verdict


def reel(n, views=1000, stay=0.33, length=22.0, keep=0.6, known=True):
    points = [
        {"elapsedVideoTimeRatio": i / 100, "audienceWatchRatio": 1.1 if i < 15 else keep}
        for i in range(1, 101)
    ]
    return {
        "episode_id": f"{n:03d}",
        "published_at": f"2026-12-{n:02d}T18:00:00Z",
        "duration_s": length,
        "format": "short",
        "totals": {"views": views, "engaged_views": round(views * stay) if known else None},
        "retention": {"points": points} if known else {"status": "not_enough_data"},
    }


def written(root, reels):
    (root / "stats").mkdir()
    for r in reels:
        (root / "stats" / f"{r['episode_id']}.json").write_text(json.dumps(r), "utf-8")
    return verdict.text(root, {"012": "Гараж"})


def test_no_reels_no_report(tmp_path):
    assert verdict.text(tmp_path, {}) is None


def test_long_reels_that_fall_are_named_as_a_likely_cause_only(tmp_path):
    reels = [reel(n) for n in range(1, 13)]
    reels += [reel(n, views=230, length=80, known=False) for n in range(13, 16)]
    text = written(tmp_path, reels)
    assert "«015»: слабше, ніж зазвичай; він значно довший" in text
    assert "YouTube покаже за 2-3 дні" in text
    assert "перегляди падають" in text and "ще не доведена" in text


def test_a_weak_start_is_told_apart_from_a_weak_middle():
    base = [reel(n) for n in range(1, 11)]
    start = verdict.reel_line(reel(11, views=300, stay=0.2), base, "а")
    middle = verdict.reel_line(reel(11, views=300, keep=0.3), base, "б")
    assert "початок не зачепив" in start and "після початку" not in start
    assert "після початку люди йшли швидше" in middle and "не зачепив" not in middle


def test_better_held_but_not_shown_wider():
    reels = [reel(n) for n in range(1, 11)] + [reel(n, stay=0.5) for n in range(11, 16)]
    assert "людей тримаємо краще, але YouTube поки не показує" in verdict.trend(reels)


def test_a_young_channel_has_no_trend_and_a_long_episode_is_not_a_reel(tmp_path):
    text = written(tmp_path, [reel(1), reel(2) | {"format": "long"}])
    assert "ще замало" in text and "«002»" not in text


def test_few_numbers_and_the_weak_spot(tmp_path):
    text = written(tmp_path, [reel(n) for n in range(1, 13)])
    assert "«Гараж»: як зазвичай." in text and "1000" not in text
    assert "Слабке місце: найбільше людей іде між 3-ю і 5-ю секундою." in text
