import datetime as dt
import json

import pytest
import yaml

from hivewood import reply
from hivewood.brain import Brain
from hivewood.cli import main
from test_bot import FakeTelegram
from test_repack import EP, NOW, Gh, bot_with, repo, tap, two_versions  # noqa: F401 - fixtures
from test_writers import Fake, data, root  # noqa: F401 - fixtures

TODAY = dt.date(2026, 12, 5)
THREAD = "UgxAbCdEf123_-456"
SAID = "Ха-ха, мій кум точно такий самий! А буде серія про зиму?"
TEXT = "Дякую, що впізнали свого кума! Хай береже вудку, бо зима близько."


def ask(where, comment=THREAD, said=SAID, reason="питання, 12 лайків", today=TODAY):
    return reply.ask(where, EP, comment=comment, said=said, reason=reason, today=today)


def path(where, n=1):
    return where / "work/replies" / f"{EP}-r{n}.yaml"


def test_ask_writes_only_a_request(repo):  # noqa: F811
    asked = ask(repo)
    assert asked.release_tag == f"reply/{EP}-r1"
    saved = reply.load(path(repo))
    assert (saved.state, saved.comment, saved.said, saved.asked_on) == (
        "asked",
        THREAD,
        SAID,
        "2026-12-05",
    )


@pytest.mark.parametrize(
    "comment, said, why_",
    [
        ("short", SAID, "not a top-level comment id"),
        (THREAD + ".reply1", SAID, "not a top-level comment id"),
        (THREAD, "  ", "text is needed"),
        (THREAD, "a" * 2001, "at most 2000"),
    ],
)
def test_ask_refuses_a_bad_request(repo, comment, said, why_):  # noqa: F811
    with pytest.raises(reply.ReplyError, match=why_):
        ask(repo, comment=comment, said=said)


def test_ask_needs_a_reason(repo):  # noqa: F811
    with pytest.raises(reply.ReplyError, match="reason is needed"):
        ask(repo, reason=" ")


def test_only_a_released_episode(repo):  # noqa: F811
    (repo / "queue.yaml").write_text(
        yaml.safe_dump({"items": [{"episode": EP, "state": "approved"}]})
    )
    with pytest.raises(reply.ReplyError, match="not released"):
        ask(repo)


def test_one_request_per_comment_and_twenty_a_day(repo):  # noqa: F811
    ask(repo)
    with pytest.raises(reply.ReplyError, match="already asked"):
        ask(repo)
    for i in range(19):
        ask(repo, comment=f"UgxComment{i:04d}")
    with pytest.raises(reply.ReplyError, match="20 replies"):
        ask(repo, comment="UgxOneMore0001")
    ask(repo, comment="UgxOneMore0001", today=TODAY + dt.timedelta(days=1))


def test_the_whole_way_comment_job_tap_release(repo, data):  # noqa: F811
    fake = Fake({"text": TEXT})
    telegram = FakeTelegram()
    bot = bot_with(repo, telegram)
    ask(repo)
    reply.tick(bot, NOW, Brain(root=repo, runner=fake, data=data))

    assert "Шо ти, куме" in fake.stdins[0]  # his words go with the job
    assert f"<<<COMMENT\n{SAID}\nCOMMENT>>>" in fake.stdins[0]
    pending = reply.load(path(repo))
    assert (pending.state, pending.text, pending.message_id) == ("pending", TEXT, 51)
    text, buttons = telegram.messages[-1][1], telegram.messages[-1][2]
    assert SAID in text and TEXT in text and "12 лайків" in text
    assert [b[1] for b in buttons[0]] == [f"rok:{EP}-r1", f"rno:{EP}-r1"]

    tap(bot, "rok", f"{EP}-r1")
    approved = reply.load(path(repo))
    assert approved.state == "approved"
    gh = Gh()
    reply.publish(approved, now=NOW, runner=gh)
    tag, files, args = gh.created[0]
    assert tag == f"reply/{EP}-r1"
    assert json.loads(files["manifest.json"]) == {
        "v": 2,
        "kind": "reply",
        "id": f"{EP}-r1",
        "release_at": "2026-12-05T09:00:00+00:00",
        "ai": True,
        "target": f"reel/{EP}",
        "comment": THREAD,
    }
    assert files["reply.txt"] == TEXT
    assert set(files) == {"manifest.json", "reply.txt"}
    assert SAID not in " ".join(args)  # a stranger's words stay off the public release


def test_nothing_is_released_without_his_tap(repo):  # noqa: F811
    for state in ("asked", "pending", "rejected", "failed"):
        waiting = reply.Reply(EP, 1, THREAD, SAID, "r", state=state, text=TEXT)
        with pytest.raises(reply.ReplyError, match="only an approved reply"):
            reply.publish(waiting, now=NOW, runner=Gh())


def test_a_draft_not_written_by_the_job_is_refused(repo):  # noqa: F811
    unwritten = reply.Reply(EP, 1, THREAD, SAID, "r", state="approved", text="")
    with pytest.raises(reply.ReplyError, match="only an approved reply"):
        reply.publish(unwritten, now=NOW, runner=Gh())


def test_a_bad_answer_goes_back_to_the_job(repo, data):  # noqa: F811
    answers = ({"text": "Дивіться https://x.com"}, {"text": "#плітківці"}, {"text": TEXT})
    fake = Fake(*answers)
    ask(repo)
    reply.tick(bot_with(repo), NOW, Brain(root=repo, runner=fake, data=data))
    assert len(fake.stdins) == 3
    assert "text: no links" in fake.stdins[1] and "text: no hashtags" in fake.stdins[2]
    assert reply.load(path(repo)).text == TEXT


def test_mat_and_strong_words_never_pass(repo, data):  # noqa: F811
    from brain import flavour

    folk = flavour.load(data)
    assert "reply: мат, never in a script" in reply.problems("Та пішов ти нахуй.", folk, repo)
    assert any("strong" in p for p in reply.problems("Ну й срака.", folk, repo))
    assert reply.problems("a" * 501, folk, repo) == ["text: 501 characters, at most 500"]
    assert reply.problems(TEXT, folk, repo) == []


def test_reject_posts_nothing(repo, data):  # noqa: F811
    bot = bot_with(repo)
    ask(repo)
    reply.tick(bot, NOW, Brain(root=repo, runner=Fake({"text": TEXT}), data=data))
    tap(bot, "rno", f"{EP}-r1")
    assert reply.load(path(repo)).state == "rejected"
    tap(bot, "rok", f"{EP}-r1")  # a stale button does nothing
    assert reply.load(path(repo)).state == "rejected"


def test_approved_reply_is_released_by_the_worker(repo, monkeypatch):  # noqa: F811
    reply.save(repo, reply.Reply(EP, 1, THREAD, SAID, "r", state="approved", text=TEXT))
    monkeypatch.setattr(reply, "publish", lambda r, now, target: r.release_tag)
    telegram = FakeTelegram()
    reply.tick(bot_with(repo, telegram), NOW)
    done = reply.load(path(repo))
    assert (done.state, done.tag) == ("released", f"reply/{EP}-r1")
    assert "передано у postpilot" in telegram.messages[-1][1]


def test_a_reply_under_a_pair_goes_to_its_youtube_release(repo, data, monkeypatch):  # noqa: F811
    two_versions(repo)
    gh, publish = Gh(), reply.publish
    monkeypatch.setattr(reply, "publish", lambda r, **k: publish(r, **k, runner=gh))
    fake, bot = Fake({"text": TEXT}), bot_with(repo)
    ask(repo)
    reply.tick(bot, NOW, Brain(root=repo, runner=fake, data=data))
    assert "Рядок 4." in fake.stdins[0] and "Рядок 3." not in fake.stdins[0]  # what they saw
    tap(bot, "rok", f"{EP}-r1")
    reply.tick(bot, NOW)
    assert json.loads(gh.created[0][1]["manifest.json"])["target"] == f"reel/{EP}-short"


def test_a_failed_job_is_reported_not_raised(repo, data):  # noqa: F811
    ask(repo)
    telegram = FakeTelegram()
    broken = Fake(*({"text": "#"} for _ in range(5)))
    reply.tick(bot_with(repo, telegram), NOW, Brain(root=repo, runner=broken, data=data))
    assert reply.load(path(repo)).state == "failed"
    assert "не написано" in telegram.messages[-1][1]


def test_cli_writes_the_request(repo, capsys):  # noqa: F811
    code = main(
        ["reply", "--root", str(repo), EP, "--comment", THREAD, "--said", SAID, "--reason", "q"]
    )
    assert code == 0 and capsys.readouterr().out.strip() == f"reply/{EP}-r1"
    code = main(
        ["reply", "--root", str(repo), EP, "--comment", THREAD, "--said", SAID, "--reason", "q"]
    )
    assert code == 1 and "already asked" in capsys.readouterr().err
