import datetime as dt
import json
import shutil
from pathlib import Path

import pytest
import yaml
from brain import flavour

from hivewood import writers
from hivewood.brain import Brain, BrainError, Run
from hivewood.cli import build_parser
from hivewood.episode import validate_path

REPO = Path(__file__).resolve().parent.parent
SNAPSHOT = REPO / "research" / "2026-11-27-hand.yaml"
DATE = dt.date(2026, 11, 29)


def answer(data):
    body = {"type": "result", "subtype": "success", "is_error": False, "result": ""}
    return Run(0, json.dumps(body | {"structured_output": data}))


class Fake:
    """Answers each `claude -p` call with the next canned answer; keeps every stdin."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.stdins = []

    def __call__(self, args, stdin, cwd, timeout):
        self.stdins.append(stdin)
        return answer(self.answers.pop(0))


def entry(folder: Path, name: str, **meta):
    folder.mkdir(parents=True, exist_ok=True)
    head = yaml.safe_dump(meta, allow_unicode=True)
    (folder / f"{name}.md").write_text(f"---\n{head}---\n", encoding="utf-8")


@pytest.fixture
def root(tmp_path):
    """A repo copy with the docs, cast, scenes and prompts the jobs read."""
    repo = tmp_path / "repo"
    for part in ("characters", "scenes", "sounds", "prompts", "research"):
        shutil.copytree(REPO / part, repo / part)
    (repo / "docs").mkdir()
    for doc in ("01-spec.md", "virality-model.md"):
        shutil.copy(REPO / "docs" / doc, repo / "docs" / doc)
    shutil.copy(REPO / "growth.yaml", repo / "growth.yaml")
    return repo


S1, E1, M1, Q1 = (
    "01S0000000000000000000000S",
    "01E0000000000000000000000E",
    "01M0000000000000000000000M",
    "01Q0000000000000000000000Q",
)
FOLK = [
    ("saying", S1, "Не кажи гоп", "none", "public-domain"),
    ("word", E1, "срака", "edge", "public-domain"),
    ("word", M1, "(мат)", "mat", "public-domain"),
    ("humour", Q1, "Чужа гумореска про кума", "none", "quoted"),
]


@pytest.fixture
def data(tmp_path):
    """A brain data clone: one of his phrases and four folk items."""
    brain = tmp_path / "brain"
    entry(brain / "entries" / "phrase", "p1", kind="phrase", text="Шо ти, куме, як не рідний")
    folk = brain / "folk"
    for kind, key, text, rude, rights in FOLK:
        entry(
            folk / kind,
            key,
            id=key,
            kind=kind,
            text=text,
            rude=rude,
            rights=rights,
            source={"title": "test"},
            tags=[],
        )
    return brain


def brain(root, data, *answers):
    fake = Fake(*answers)
    return Brain(root=root, runner=fake, data=data), fake


IDEA = {
    "title": "Вудка з будильником",
    "source": "cat-logic",
    "heroes": ["opanas", "stepan"],
    "situation": "Опанас придумав рибалку, на якій можна спати.",
    "hook": "Опанас тягне вудку з будильником.",
    "ending": "Будильник дзвонить знову.",
    "political": False,
    "why": "V1, V4",
}


def script_answer(**change):
    base = {
        "title": "Вудка з дзвіночком",
        "scene": "fence",
        "political": False,
        "hook": "Опанас тягне через тин вудку з будильником.",
        "situation": "Кум придумав рибалку, на якій можна спати.",
        "loop": "Останній дзвоник збігається з першим кадром.",
        "post": "Опанас винайшов рибалку, на якій можна спати.",
        "estimate_s": 15,
        "lines": [
            {"who": "opanas", "ua": "Степане, риба клює, а я сплю!", "action": "point"},
            {"who": "stepan", "ua": "Не кажи гоп, куме.", "flavour": f"folk:{S1}"},
            {"who": "odarka", "ua": "А корову хто доїтиме?", "flavour": "his"},
        ],
    }
    return base | change


def verdict(**bad):
    rules = [{"id": c, "ok": c not in bad, "why": bad.get(c, "добре")} for c in writers.RULES]
    marks = {"V1": 2, "V2": 2, "V3": 2, "V4": 1, "V5": 2, "V6": 1, "V7": 1} | bad.get("marks", {})
    items = [{"id": v, "mark": m, "why": "так"} for v, m in marks.items()]
    return {"rules": rules, "items": items}


# --- the docs the jobs read -------------------------------------------------------------


def test_weights_and_bar_come_from_the_model():
    weight, bar = writers.weights(REPO)
    assert sum(weight.values()) == 100
    assert sorted(weight) == [f"V{n}" for n in range(1, 8)]
    assert bar == 70


def test_show_holds_heroes_and_content_rules():
    text = writers.show(REPO)
    assert "Engine of plain episodes" in text and "C6 Blush test" in text
    assert "## 4. Core flow" not in text


def test_rework_answers_like_a_script():
    prompts = REPO / "prompts"
    assert (prompts / "rework.schema.json").read_text() == (
        prompts / "script.schema.json"
    ).read_text()


def test_folk_block_drops_mat_and_marks_quoted_as_manner(data):
    block = flavour.block(flavour.load(data))
    assert f"{S1} | saying | none | Не кажи гоп" in block
    assert "(мат)" not in block
    assert Q1 not in block and "«Чужа гумореска про кума»" in block


# --- ideas ------------------------------------------------------------------------------


def test_three_ideas_name_their_source_and_heroes(root, data):
    ideas = [IDEA, IDEA | {"source": "mother-in-law"}, IDEA | {"source": "did-i-baba"}]
    b, fake = brain(root, data, {"ideas": ideas})
    found = writers.ideas(b, root / "research" / SNAPSHOT.name)
    assert [i["source"] for i in found] == ["cat-logic", "mother-in-law", "did-i-baba"]
    assert all(i["heroes"] and i["snapshot"].endswith(SNAPSHOT.name) for i in found)
    assert "joke-card-putin" in fake.stdins[0]  # the snapshot is in the task
    assert "Шо ти, куме" not in fake.stdins[0]  # ideas do not need his words


def test_idea_with_an_unknown_source_or_hero_goes_back(root, data):
    bad = [IDEA | {"source": "made-up"}, IDEA | {"heroes": ["pylyp"]}, IDEA]
    b, fake = brain(root, data, {"ideas": bad}, {"ideas": [IDEA] * 3})
    writers.ideas(b, root / "research" / SNAPSHOT.name)
    assert "source 'made-up' is not a snapshot item id" in fake.stdins[1]
    assert "unknown hero 'pylyp'" in fake.stdins[1]


# --- script and rework ------------------------------------------------------------------


def test_script_writes_a_valid_episode(root, data):
    b, fake = brain(root, data, script_answer())
    idea = IDEA | {"snapshot": "research/2026-11-27-hand.yaml"}
    path = writers.script(b, idea, "001-vudka", DATE)
    assert path == root / "episodes" / "001-vudka" / "episode.yaml"
    assert validate_path(path, root) == []
    episode = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert episode["source"] == "research/2026-11-27-hand.yaml#cat-logic"
    assert episode["date"] == DATE and episode["estimate_s"] == 15
    assert "Шо ти, куме" in fake.stdins[0]  # his words
    assert f"{S1} | saying" in fake.stdins[0]  # the folk library


def test_invalid_script_goes_back_with_the_validator_errors(root, data):
    wrong = script_answer(scene="moon")
    b, fake = brain(root, data, wrong, script_answer())
    writers.script(b, IDEA, "001-vudka", DATE)
    assert "unknown scene 'moon'" in fake.stdins[1]


def test_growth_brief_reaches_the_script_and_hashtags_are_counted(root, data):
    levers = yaml.safe_load((root / "growth.yaml").read_text(encoding="utf-8"))
    levers["briefs"]["hook"] = "предмет, якого не чекаєш"
    (root / "growth.yaml").write_text(yaml.safe_dump(levers, allow_unicode=True), "utf-8")
    tagged = script_answer(post="Кум винайшов рибалку уві сні. #рибалка")
    b, fake = brain(root, data, tagged, script_answer())
    writers.script(b, IDEA, "001-vudka", DATE)
    assert "Hook: предмет, якого не чекаєш" in fake.stdins[0]
    assert "post has 1 hashtags, at most 0" in fake.stdins[1]


def test_no_aims_without_growth_changes(root, data):
    b, fake = brain(root, data, script_answer())
    writers.script(b, IDEA, "001-vudka", DATE)
    assert "Aims for now" not in fake.stdins[0]


def test_three_bad_scripts_raise_and_write_nothing(root, data):
    wrong = script_answer(scene="moon")
    b, _ = brain(root, data, wrong, wrong, wrong)
    with pytest.raises(BrainError, match="3 спроби"):
        writers.script(b, IDEA, "001-vudka", DATE)
    assert not (root / "episodes" / "001-vudka").exists()


def test_rework_keeps_id_date_source_and_sends_the_note(root, data):
    b, _ = brain(root, data, script_answer())
    first = writers.script(b, IDEA, "001-vudka", DATE)
    b, fake = brain(root, data, script_answer(title="Будильник на щуку"))
    path = writers.rework(b, first, "Коротше, і хай Одарка виграє.")
    episode = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert (episode["id"], episode["date"]) == ("001-vudka", DATE)
    assert episode["title"] == "Будильник на щуку"
    assert "Коротше, і хай Одарка виграє." in fake.stdins[0]
    assert "Вудка з дзвіночком" in fake.stdins[0]  # the old episode


# --- flavour rules ----------------------------------------------------------------------


def lines(*texts, flavour=None):
    return {
        "hook": "Опанас біля тину.",
        "lines": [
            {"who": "opanas", "ua": t} | ({"flavour": flavour} if flavour else {}) for t in texts
        ],
    }


def test_flavour_accepts_his_words_free_folk_and_late_edge(data):
    items = flavour.load(data)
    ep = lines("Куме!", "Ну й срака з тим будильником.")
    ep["lines"][0]["flavour"] = "his"
    ep["lines"][1]["flavour"] = f"folk:{E1}"
    assert writers.flavour_problems(ep, items) == []


@pytest.mark.parametrize(
    ("episode", "problem"),
    [
        (lines("Куме!", "Та пішов ти нахуй."), "lines[2].ua: мат, never in a script"),
        (lines("Ну й срака, куме!"), "no strong words in the hook or the first line"),
        (lines("Куме!", flavour="folk:NOPE"), "folk:NOPE is not in the folk library"),
        (lines("Куме!", flavour="joke"), "'joke' is neither 'his' nor 'folk:<id>'"),
        (lines("Куме!", flavour=f"folk:{M1}"), f"folk:{M1} is мат"),
        (lines("Куме!", flavour=f"folk:{Q1}"), f"folk:{Q1} is rights: quoted"),
        (lines("Куме!", "а", "б", "в", flavour=f"folk:{E1}"), "4 lines of edge лайка"),
        (lines("Куме!", "А він: чужа гумореска про кума!"), "verbatim from a rights: quoted item"),
    ],
)
def test_flavour_problems(data, episode, problem):
    assert any(problem in p for p in writers.flavour_problems(episode, flavour.load(data)))


def flavoured(who, *marks):
    lines = [{"who": who, "ua": f"Рядок {n}.", "flavour": m} for n, m in enumerate(marks, 1)]
    return {"hook": "Опанас біля тину.", "lines": lines}


RULES = writers.rules(REPO)


def test_flavour_yaml_holds_his_numbers():
    assert RULES == flavour.Rules(hero="opanas", hero_his=0.6, others_his=0.3, slack=1, edge_max=2)


@pytest.mark.parametrize(
    "episode",
    [
        flavoured("opanas", "his", "his", "his", f"folk:{S1}", f"folk:{S1}"),  # 3 of 5, want 3
        flavoured("opanas", "his", "his", f"folk:{S1}", f"folk:{S1}", f"folk:{S1}"),  # 2, ±1
        flavoured("stepan", "his", f"folk:{S1}", f"folk:{S1}", f"folk:{S1}", f"folk:{S1}"),
    ],
)
def test_flavour_on_the_shares(data, episode):
    assert writers.flavour_problems(episode, flavour.load(data), RULES) == []


@pytest.mark.parametrize(
    ("episode", "problem"),
    [
        (
            flavoured("opanas", *[f"folk:{S1}"] * 5),
            "opanas (his hero) have 0 of 5 flavoured lines from his words, want 3",
        ),
        (
            flavoured("stepan", *["his"] * 5),
            "the other heroes have 5 of 5 flavoured lines from his words, want 2",
        ),
    ],
)
def test_flavour_off_the_shares(data, episode, problem):
    found = writers.flavour_problems(episode, flavour.load(data), RULES)
    assert any(problem in p for p in found), found


def test_script_off_the_shares_goes_back_with_the_counts(root, data):
    off = script_answer(
        lines=[{"who": "stepan", "ua": f"Рядок {n}.", "flavour": "his"} for n in range(4)]
    )
    b, fake = brain(root, data, off, script_answer())
    writers.script(b, IDEA, "001-vudka", DATE)
    assert "60% `his`" in fake.stdins[0]  # the prompt names the shares
    assert "the other heroes have 4 of 4 flavoured lines from his words" in fake.stdins[1]


@pytest.mark.parametrize("word", ["хто там сцить", "цюняй", "пуцька"])
def test_new_edge_words_are_strong(word):
    assert writers.STRONG.search(word)


# --- review -----------------------------------------------------------------------------


def write_episode(root, **change):
    episode = writers._episode(script_answer(**change), "001-vudka", DATE, "hand")
    return writers._write(root, episode)


def test_review_counts_the_score_itself(root, data):
    path = write_episode(root)
    b, fake = brain(root, data, verdict())
    result = writers.review(b, path)
    # V1 25 + V2 15 + V3 20 + V4 5 + V5 10 + V6 5 + V7 5
    assert result["total"] == 85 and result["pass"] is True
    assert result["weakest"] == ["V4", "V6", "V7"]
    assert "Шо ти, куме" not in fake.stdins[0]
    saved = yaml.safe_load((path.parent / "review.yaml").read_text(encoding="utf-8"))
    assert saved["total"] == 85


def test_review_rejects_a_planted_taboo_line(root, data):
    path = write_episode(root)
    b, _ = brain(root, data, verdict(C1="жарт про полонених у рядку 2"))
    result = writers.review(b, path)
    assert result["pass"] is False and result["broken"] == ["C1"]
    assert result["total"] is None  # a broken rule is not scored


def test_review_rejects_mat_in_the_first_seconds_even_if_the_model_misses_it(root, data):
    first = {"who": "opanas", "ua": "Бля, куме, клює!", "action": "point"}
    path = write_episode(root, lines=[first, *script_answer()["lines"][1:]])
    b, _ = brain(root, data, verdict())  # the model says every rule is fine
    result = writers.review(b, path)
    assert result["pass"] is False and result["broken"] == ["C2"]
    assert "мат" in next(r["why"] for r in result["rules"] if r["id"] == "C2")


def test_review_fails_without_a_hook_whatever_the_total(root, data):
    path = write_episode(root)
    marks = {"V1": 0, "V2": 2, "V3": 2, "V4": 2, "V5": 2, "V6": 2, "V7": 2}
    b, _ = brain(root, data, verdict(marks=marks))
    result = writers.review(b, path)
    assert result["total"] == 75 and result["pass"] is False


def test_review_wants_every_rule_and_item_in_order(root, data):
    path = write_episode(root)
    shuffled = verdict()
    shuffled["items"].reverse()
    b, fake = brain(root, data, shuffled, verdict())
    writers.review(b, path)
    assert "give rules" in fake.stdins[1]


def test_cli_knows_the_brain_jobs():
    parser = build_parser()
    args = parser.parse_args(["script", "ideas/x.yaml", "2", "001-vudka", "--date", "2026-11-29"])
    assert (args.number, args.id, args.date) == (2, "001-vudka", DATE)
    assert parser.parse_args(["rework", "episodes/001-vudka", "коротше"]).note == "коротше"


# --- picking folk items for one episode -------------------------------------------------


def test_rework_sends_the_folk_items_the_episode_already_uses(root, data, monkeypatch):
    monkeypatch.setattr(writers, "PICK", flavour.Pick(size=1))
    b, _ = brain(root, data, script_answer())
    first = writers.script(b, IDEA, "001-vudka", DATE)
    b, fake = brain(root, data, script_answer())
    writers.rework(b, first, "Коротше.")
    assert f"{S1} | saying" in fake.stdins[0]
