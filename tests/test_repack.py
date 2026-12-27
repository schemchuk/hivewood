import datetime as dt
import json
import subprocess
from pathlib import Path

import pytest
import yaml

from hivewood import repack
from hivewood.bot import BotController
from hivewood.brain import Brain
from hivewood.cli import main
from hivewood.telegram import Update
from test_bot import OWNER, FakeTelegram
from test_writers import FOLK, Fake, data, root  # noqa: F401 - fixtures

EP = "004-20261203"
NOW = dt.datetime(2026, 12, 5, 9, 0, tzinfo=dt.UTC)
POST = "Кум Опанас винайшов рибалку, на якій можна спати. А ви б так змогли?"


@pytest.fixture
def repo(root):  # noqa: F811
    folder = root / "episodes" / EP
    folder.mkdir(parents=True)
    episode = {
        "id": EP,
        "title": "Вудка з дзвіночком",
        "date": dt.date(2026, 12, 3),
        "source": "fixture",
        "scene": "fence",
        "political": False,
        "hook": "Опанас тягне через тин вудку з будильником.",
        "situation": "Кум придумав рибалку, на якій можна спати.",
        "loop": "Останній дзвоник збігається з першим кадром.",
        "post": POST,
        "estimate_s": 15,
        "lines": [{"who": "opanas", "ua": "Степане, риба клює, а я сплю!", "action": "point"}],
    }
    (folder / "episode.yaml").write_text(yaml.safe_dump(episode, allow_unicode=True), "utf-8")
    queue = {"items": [{"episode": EP, "state": "released", "release_tag": f"reel/{EP}"}]}
    (root / "queue.yaml").write_text(yaml.safe_dump(queue), "utf-8")
    return root


class Gh:
    """`gh release view` says no such release; `create` keeps the files it was given."""

    def __init__(self, exists=False, fail=False):
        self.exists, self.fail = exists, fail
        self.created = []

    def __call__(self, args, **_):
        if args[2] == "view":
            return subprocess.CompletedProcess(args, 0 if self.exists else 1, "", "")
        files = {Path(a).name: Path(a).read_text("utf-8") for a in args if a.startswith("/")}
        self.created.append((args[3], files, args))
        return subprocess.CompletedProcess(args, 1 if self.fail else 0, "", "")


def new(title="Кум спить, а риба клює", post="Рибалка, на якій можна спати. А ви б змогли?"):
    return {"title": title, "post": post}


def bot_with(repo, telegram=None):
    return BotController(repo, telegram or FakeTelegram(), OWNER)


def tap(bot, action, key, message_id=51):
    bot.handle(
        Update(10, "button", OWNER, OWNER, message_id, callback_id="cb", data=f"{action}:{key}")
    )


def test_default_title_is_postpilots_first_line_or_sentence():
    assert repack.default_title("Перший рядок\nдругий") == "Перший рядок"
    long = "Коротке речення. " + "дуже " * 30
    assert repack.default_title(long) == "Коротке речення."
    assert repack.default_title("слово " * 30) == ""


def test_ask_writes_only_a_request(repo):
    edit = repack.ask(repo, EP, brief="  ширше  коло, жарт про рибалку ", reason="CTR 2.1% < 4%")
    assert edit.release_tag == f"edit/{EP}-1"
    saved = repack.load(repo / "work/edits" / f"{EP}-1.yaml")
    assert (saved.state, saved.brief) == ("asked", "ширше коло, жарт про рибалку")


@pytest.mark.parametrize(
    "brief, reason, why",
    [("", "x", "brief is needed"), ("a" * 301, "x", "at most 300"), ("b", " ", "reason")],
)
def test_ask_refuses_a_bad_request(repo, brief, reason, why):
    with pytest.raises(repack.RepackError, match=why):
        repack.ask(repo, EP, brief=brief, reason=reason)


def test_only_a_released_episode_and_one_open_edit(repo):
    (repo / "queue.yaml").write_text(
        yaml.safe_dump({"items": [{"episode": EP, "state": "approved"}]})
    )
    with pytest.raises(repack.RepackError, match="not released"):
        repack.ask(repo, EP, brief="b", reason="r")
    (repo / "queue.yaml").write_text(
        yaml.safe_dump({"items": [{"episode": EP, "state": "released"}]})
    )
    repack.ask(repo, EP, brief="b", reason="r")
    with pytest.raises(repack.RepackError, match="still open"):
        repack.ask(repo, EP, brief="b", reason="r")


def test_the_whole_way_brief_job_tap_release(repo, data):  # noqa: F811
    fake = Fake(new())
    telegram = FakeTelegram()
    bot = bot_with(repo, telegram)
    repack.ask(repo, EP, brief="жарт про рибалку", reason="CTR 2.1%")
    repack.tick(bot, NOW, Brain(root=repo, runner=fake, data=data))

    assert "Шо ти, куме" in fake.stdins[0]  # his words go with the job
    assert "жарт про рибалку" in fake.stdins[0] and POST in fake.stdins[0]
    edit = repack.load(repo / "work/edits" / f"{EP}-1.yaml")
    assert edit.state == "pending" and edit.message_id == 51
    assert (
        edit.old_post == POST
        and edit.old_title == "Кум Опанас винайшов рибалку, на якій можна спати. А ви б так змогли?"
    )
    text, buttons = telegram.messages[-1][1], telegram.messages[-1][2]
    assert "Стане:\nКум спить, а риба клює" in text and "CTR 2.1%" in text
    assert [b[1] for b in buttons[0]] == [f"eok:{EP}-1", f"eno:{EP}-1"]

    tap(bot, "eok", f"{EP}-1")
    assert repack.load(repo / "work/edits" / f"{EP}-1.yaml").state == "approved"
    gh = Gh()
    edit = repack.load(repo / "work/edits" / f"{EP}-1.yaml")
    repack.publish(edit, now=NOW, runner=gh)
    tag, files, _ = gh.created[0]
    assert tag == f"edit/{EP}-1"
    manifest = json.loads(files["manifest.json"])
    assert manifest == {
        "v": 2,
        "kind": "edit",
        "id": f"{EP}-1",
        "release_at": "2026-12-05T09:00:00+00:00",
        "ai": True,
        "target": f"reel/{EP}",
    }
    assert files["title.txt"] == "Кум спить, а риба клює"
    assert "AI-generated" not in files["description.txt"]


def test_a_bad_answer_goes_back_to_the_job(repo, data):  # noqa: F811
    fake = Fake(new(title="Кум\nспить"), new(post="#a #b ok?"), new())
    repack.ask(repo, EP, brief="b", reason="r")
    repack.tick(bot_with(repo), NOW, Brain(root=repo, runner=fake, data=data))
    assert len(fake.stdins) == 3
    assert "title: one line" in fake.stdins[1]


def test_mat_never_passes(repo, data):  # noqa: F811
    from brain import flavour

    episode = yaml.safe_load((repo / "episodes" / EP / "episode.yaml").read_text("utf-8"))
    world, folk = repack.World.load(repo), flavour.load(data)
    found = repack.problems("Кум спить", "Та пішов ти нахуй.", episode, world, folk, repo)
    assert "post: мат, never in a script" in found
    assert repack.problems("Кум спить", POST, episode, world, folk, repo) == []


def test_reject_leaves_youtube_alone(repo, data):  # noqa: F811
    bot = bot_with(repo)
    repack.ask(repo, EP, brief="b", reason="r")
    repack.tick(bot, NOW, Brain(root=repo, runner=Fake(new()), data=data))
    tap(bot, "eno", f"{EP}-1")
    assert repack.load(repo / "work/edits" / f"{EP}-1.yaml").state == "rejected"
    tap(bot, "eok", f"{EP}-1")  # a stale button does nothing
    assert repack.load(repo / "work/edits" / f"{EP}-1.yaml").state == "rejected"


def test_approved_edit_is_released_by_the_worker(repo, monkeypatch):
    edit = repack.Edit(EP, 1, "r", brief="b", state="approved", title="T", post="P")
    repack.save(repo, edit)
    monkeypatch.setattr(repack, "publish", lambda e, now, target: e.release_tag)
    telegram = FakeTelegram()
    repack.tick(bot_with(repo, telegram), NOW)
    done = repack.load(repo / "work/edits" / f"{EP}-1.yaml")
    assert (done.state, done.tag) == ("released", f"edit/{EP}-1")
    assert "передано у postpilot" in telegram.messages[-1][1]


def two_versions(repo):
    """The episode as released in two versions (T100)."""
    path = repo / "episodes" / EP / "episode.yaml"
    episode = yaml.safe_load(path.read_text("utf-8"))
    episode["lines"] = [{"who": "opanas", "ua": f"Рядок {n}."} for n in range(1, 5)]
    path.write_text(yaml.safe_dump(episode | {"short": [1, 2, 4]}, allow_unicode=True), "utf-8")
    tags = {"release_tag": f"reel/{EP}", "short_tag": f"reel/{EP}-short"}
    queue = {"items": [{"episode": EP, "state": "released"} | tags]}
    (repo / "queue.yaml").write_text(yaml.safe_dump(queue), "utf-8")


def test_an_edit_of_a_pair_goes_to_its_youtube_release(repo, data, monkeypatch):  # noqa: F811
    two_versions(repo)
    gh, publish = Gh(), repack.publish
    monkeypatch.setattr(repack, "publish", lambda e, **k: publish(e, **k, runner=gh))
    fake, bot = Fake(new()), bot_with(repo)
    repack.ask(repo, EP, brief="жарт про рибалку", reason="CTR 2.1%")
    repack.tick(bot, NOW, Brain(root=repo, runner=fake, data=data))
    assert "Рядок 4." in fake.stdins[0] and "Рядок 3." not in fake.stdins[0]
    tap(bot, "eok", f"{EP}-1")
    repack.tick(bot, NOW)
    tag, files, _ = gh.created[0]
    assert tag == f"edit/{EP}-1"
    assert json.loads(files["manifest.json"])["target"] == f"reel/{EP}-short"


def test_a_failed_release_is_reported_not_raised(repo, monkeypatch):
    repack.save(repo, repack.Edit(EP, 1, "r", brief="b", state="approved", title="T", post="P"))

    def boom(e, now, target):
        raise repack.RepackError("gh exit 1")

    monkeypatch.setattr(repack, "publish", boom)
    telegram = FakeTelegram()
    repack.tick(bot_with(repo, telegram), NOW)
    assert repack.load(repo / "work/edits" / f"{EP}-1.yaml").state == "failed"
    assert "gh exit 1" in telegram.messages[-1][1]


def test_gh_error_of_a_failed_release_reaches_the_journal(caplog):
    edit = repack.Edit(EP, 1, "r", brief="b", state="approved", title="T", post="P")

    def gh(command, **kwargs):
        return subprocess.CompletedProcess(command, 1, "", "HTTP 502: upload failed")

    with pytest.raises(repack.RepackError):
        repack.publish(edit, now=NOW, runner=gh)
    assert "HTTP 502: upload failed" in caplog.text


def test_undo_puts_back_what_the_edit_replaced_without_a_tap(repo, monkeypatch):
    first = repack.Edit(EP, 1, "r", brief="b", state="released", title="Нова", post="Новий опис")
    first.old_title, first.old_post = "Стара", POST
    repack.save(repo, first)
    undo = repack.undo(repo, EP, 1, reason="views fell")
    assert undo.release_tag == f"edit/{EP}-2"
    monkeypatch.setattr(repack, "publish", lambda e, now, target: e.release_tag)
    repack.tick(bot_with(repo), NOW)
    done = repack.load(repo / "work/edits" / f"{EP}-2.yaml")
    assert (done.state, done.title, done.post) == ("released", "Стара", POST)
    assert (done.old_title, done.old_post) == ("Нова", "Новий опис")
    assert repack.current(repo, EP) == ("Стара", POST)


def test_undo_needs_a_released_edit(repo):
    with pytest.raises(repack.RepackError, match="no such released edit"):
        repack.undo(repo, EP, 1, reason="r")


def test_an_existing_release_counts_as_done(repo):
    gh = Gh(exists=True)
    edit = repack.Edit(EP, 1, "r", brief="b", state="approved", title="T", post="P")
    assert repack.publish(edit, now=NOW, runner=gh) == f"edit/{EP}-1"
    assert gh.created == []


def test_cli_prints_the_future_tag(repo, capsys):
    code = main(["repack", EP, "--brief", "жарт", "--reason", "CTR 2%", "--root", str(repo)])
    assert code == 0 and capsys.readouterr().out.strip() == f"edit/{EP}-1"
    code = main(["repack", EP, "--brief", "жарт", "--reason", "CTR 2%", "--root", str(repo)])
    assert code == 1 and "still open" in capsys.readouterr().err
