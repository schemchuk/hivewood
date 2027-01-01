import datetime as dt
import json
import shutil
from pathlib import Path

import pytest
import yaml
from brain import flavour

from hivewood import short, writers
from hivewood.brain import Brain, BrainError, Run
from hivewood.cli import build_parser
from hivewood.episode import validate_path
from hivewood.timing import estimate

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
    shutil.copy(REPO / "tests/fixtures/growth.yaml", repo / "growth.yaml")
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
    "heroes": ["opanas", "stepan", "odarka"],
    "situation": "Опанас придумав рибалку, на якій можна спати.",
    "hook": "Опанас тягне вудку з будильником.",
    "ending": "Будильник дзвонить знову.",
    "political": False,
    "why": "V1, V4",
}


def script_answer(narrated=True, **change):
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
            {
                "who": "opanas",
                "ua": "Степане, риба клює, а я сплю!",
                "action": "point",
                "flavour": "his",
            },
            {"who": "stepan", "ua": "Не кажи гоп, куме Опанасе.", "flavour": f"folk:{S1}"},
            {"who": "odarka", "ua": "А корову хто доїтиме?", "flavour": "his"},
        ],
    }
    got = base | change
    if narrated:  # the narrator opens and closes every reel (T78)
        got["lines"] = [OPEN, *got["lines"], CLOSE]
    return got


OPEN = {"who": "narrator", "ua": "Опанас рибалить через тин."}
CLOSE = {"who": "narrator", "ua": "Так і спить з тих пір."}


def verdict(**bad):
    rules = [{"id": c, "ok": c not in bad, "why": bad.get(c, "добре")} for c in writers.RULES]
    marks = {"V1": 2, "V2": 2, "V3": 2, "V4": 1, "V5": 2, "V6": 1, "V7": 1} | bad.get("marks", {})
    items = [{"id": v, "mark": m, "why": "так"} for v, m in marks.items()]
    return {"rules": rules, "items": items, "flow": {"mark": 2, "why": "зв'язно"}}


# --- the docs the jobs read -------------------------------------------------------------


def test_weights_and_bar_come_from_the_model():
    weight, bar = writers.weights(REPO / "tests/fixtures")  # levers of 2026-12-09 (T62)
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


def test_the_writer_sees_replies_of_the_eneida_with_who_says_them(root, data):
    """T104: they are filed as humour and never reached the prompt."""
    for n in range(20):
        key = f"01K00000000000000000000{n:03}"
        entry(
            data / "folk" / "humour",
            key,
            id=key,
            kind="humour",
            text=f"Гей ти, стариганю {n}!",
            meaning="Лає старого.",
            rude="none",
            rights="public-domain",
            source={"title": "Енеїда"},
            tags=[],
        )
        path = data / "folk" / "humour" / f"{key}.md"
        path.write_text(path.read_text("utf-8") + "Хто каже: Еней до Зевса.\n", "utf-8")
    b, fake = brain(root, data, script_answer())
    writers.script(b, IDEA, "001-vudka", DATE)
    assert fake.stdins[0].count("| Еней до Зевса. Лає старого.") == writers.PICK.replies == 12


# --- ideas ------------------------------------------------------------------------------


def made(root, *casts):
    """Episodes 001.. with these heroes, one line each."""
    for n, who in enumerate(casts, start=1):
        lines = [{"who": w, "ua": "Ну."} for w in who]
        path = root / "episodes" / f"{n:03}-x" / "episode.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump({"id": f"{n:03}-x", "lines": lines}), "utf-8")


PLAIN, CHORT, BOTH = ["opanas", "stepan"], ["opanas", "chort"], ["chort", "hnidko"]
H = ["hryts"]
# Three political in a row and Гриць in 4 of the last 5: next is plain, without Гриць.
PLAIN_NEXT = (PLAIN + H, CHORT + H, BOTH + H, CHORT + H, CHORT)
TOGETHER = IDEA | {"heroes": ["odarka", "hryts", "chort", "hnidko"], "political": True}


def test_three_ideas_name_their_source_and_heroes(root, data):
    made(root, *PLAIN_NEXT)
    ideas = [IDEA, IDEA | {"source": "mother-in-law"}, IDEA | {"source": "did-i-baba"}]
    b, fake = brain(root, data, {"ideas": ideas})
    found = writers.ideas(b, root / "research" / SNAPSHOT.name)
    assert [i["source"] for i in found] == ["cat-logic", "mother-in-law", "did-i-baba"]
    assert all(i["heroes"] and i["snapshot"].endswith(SNAPSHOT.name) for i in found)
    assert "joke-card-putin" in fake.stdins[0]  # the snapshot is in the task
    assert "Шо ти, куме" not in fake.stdins[0]  # ideas do not need his words


def test_idea_with_an_unknown_source_or_hero_goes_back(root, data):
    made(root, *PLAIN_NEXT)
    bad = [IDEA | {"source": "made-up"}, IDEA | {"heroes": ["vasyl"]}, IDEA]
    b, fake = brain(root, data, {"ideas": bad}, {"ideas": [IDEA] * 3})
    writers.ideas(b, root / "research" / SNAPSHOT.name)
    assert "source 'made-up' is not a snapshot item id" in fake.stdins[1]
    assert "unknown hero 'vasyl'" in fake.stdins[1]


NEW_ONLY = IDEA | {"heroes": ["pylyp", "bzynka"]}
FIVE = ["opanas", "stepan", "odarka", "hryts", "chort"]


def test_ideas_with_only_new_heroes_pass(root, data):
    """His word 2026-12-23 (F37): no rule of who appears; Одарка, Гриць, the чорт, Гнідко
    and the core heroes are no longer asked for."""
    made(root, PLAIN, PLAIN, PLAIN)  # before: next had to be political, with Гриць
    ideas = [NEW_ONLY, IDEA | {"heroes": ["medunko"]}, IDEA | {"heroes": CHORT}]
    b, fake = brain(root, data, {"ideas": ideas})
    found = writers.ideas(b, root / "research" / SNAPSHOT.name)
    assert [i["heroes"] for i in found] == [i["heroes"] for i in ideas]
    assert len(fake.stdins) == 1  # nothing went back
    assert "Who appears is the story's choice" in fake.stdins[0]
    assert "At most 4 heroes in an episode" in fake.stdins[0]
    assert "still carry the show" not in fake.stdins[0]
    assert "guests of the core" not in fake.stdins[0]


def test_an_idea_with_five_heroes_goes_back(root, data):
    b, fake = brain(
        root, data, {"ideas": [IDEA | {"heroes": FIVE}, IDEA, IDEA]}, {"ideas": [IDEA] * 3}
    )
    writers.ideas(b, root / "research" / SNAPSHOT.name)
    assert "idea 1: 5 heroes, at most 4 on the stage" in fake.stdins[1]
    assert "idea 2:" not in fake.stdins[1]


def test_script_with_five_heroes_goes_back_and_new_heroes_pass(root, data):
    crowd = [{"who": w, "ua": "Ну."} for w in FIVE[1:]]
    first = script_answer(lines=[{"who": "opanas", "ua": "Шо ти, куме", "flavour": "his"}, *crowd])
    b, fake = brain(root, data, first, script_answer())
    path = writers.script(b, NEW_ONLY, "001-vudka", DATE)
    assert "lines: 5 heroes, at most 4 on the stage" in fake.stdins[1]
    assert path.is_file()


def test_a_script_in_yesterdays_place_goes_back(root, data):
    """His button 2026-12-23 (F38, T84): places rotate."""
    path = root / "episodes" / "001-x" / "episode.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump({"id": "001-x", "scene": "fence"}), "utf-8")
    b, fake = brain(root, data, script_answer(), script_answer(scene="well"))
    done = writers.script(b, IDEA, "002-vudka", DATE)
    assert "Places rotate" in fake.stdins[0] and "001-x at `fence`" in fake.stdins[0]
    assert "scene: fence is the place of episode 001-x" in fake.stdins[1]
    assert yaml.safe_load(done.read_text(encoding="utf-8"))["scene"] == "well"


def test_old_mix_levers_are_refused_as_lifted():
    from hivewood import growth

    data = yaml.safe_load((REPO / "tests/fixtures/growth.yaml").read_text(encoding="utf-8"))
    data["political"] = {"of_4": 3, "together": 0.5}
    data["cast"] = {"always": ["odarka"], "max_on_stage": 4}
    found = growth.problems(data)
    assert "political: lifted 2026-12-23 (spec F37)" in found
    assert "cast.always: lifted 2026-12-23 (spec F37)" in found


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
    levers = yaml.safe_load((root / "growth.yaml").read_text(encoding="utf-8"))
    levers["briefs"]["flow"] = ""  # the flow brief (T50) is the one aim set today
    levers["length"] = {"min_s": 62, "max_s": 90}  # the fixture keeps the short reels of old
    (root / "growth.yaml").write_text(yaml.safe_dump(levers, allow_unicode=True), "utf-8")
    b, fake = brain(root, data, script_answer(narrated=False, lines=longer(70)))
    writers.script(b, IDEA, "001-vudka", DATE)
    assert "Aims for now" not in fake.stdins[0]


def longer(seconds, cut=20):
    """The answer's lines, its middle one repeated to about `seconds` of speech, those of a
    short version of about `cut` seconds marked (T100)."""
    lines = script_answer()["lines"]
    while estimate(lines) < seconds:
        lines.insert(1, {"who": "stepan", "ua": "Та я ж кажу, що воно саме так і було."})
    marked = [line | {"short": True} for line in lines]
    while estimate([line for line in marked if line.get("short")]) > cut:
        inner = [n for n, line in enumerate(marked[1:-1], 1) if line.get("short")]
        if not inner:
            break
        del marked[inner[0]]["short"]
    return marked


def unmarked(lines):
    return [{k: v for k, v in line.items() if k != "short"} for line in lines]


@pytest.mark.parametrize("seconds", [30, 100])
def test_a_script_of_the_wrong_length_goes_back_while_it_is_written(root, data, seconds):
    """T90: the first long script was voiced at 91.5 s; nothing is cut after, so it is
    written to length."""
    levers = yaml.safe_load((root / "growth.yaml").read_text(encoding="utf-8"))
    levers["length"] = {"min_s": 62, "max_s": 90}
    (root / "growth.yaml").write_text(yaml.safe_dump(levers, allow_unicode=True), "utf-8")
    wrong, right = (
        script_answer(narrated=False, lines=longer(seconds)),
        script_answer(narrated=False, lines=longer(70)),
    )
    b, fake = brain(root, data, wrong, right)
    path = writers.script(b, IDEA, "001-vudka", DATE)
    assert "length: the lines take about" in fake.stdins[1] and "need 62-82 s" in fake.stdins[1]
    assert yaml.safe_load(path.read_text("utf-8"))["lines"] == unmarked(right["lines"])


def long_levers(root):
    levers = yaml.safe_load((root / "growth.yaml").read_text(encoding="utf-8"))
    levers["length"] = {"min_s": 62, "max_s": 90}
    (root / "growth.yaml").write_text(yaml.safe_dump(levers, allow_unicode=True), "utf-8")


def test_a_script_keeps_the_numbers_of_its_short_version(root, data):  # T100
    long_levers(root)
    b, _ = brain(root, data, script_answer(narrated=False, lines=longer(70)))
    path = writers.script(b, IDEA, "001-vudka", DATE)
    episode = yaml.safe_load(path.read_text("utf-8"))
    assert episode["short"][0] == 1 and episode["short"][-1] == len(episode["lines"])
    assert 18 <= estimate(short.picked(episode)) <= 24
    assert not any("short" in line for line in episode["lines"])
    assert validate_path(path, root) == []


def test_reels_short_themselves_keep_no_marks(root, data):  # T100: the levers of old
    lines = [line | {"short": n == 1} for n, line in enumerate(script_answer()["lines"])]
    b, _ = brain(root, data, script_answer(lines=lines))
    path = writers.script(b, IDEA, "001-vudka", DATE)
    assert "short" not in yaml.safe_load(path.read_text("utf-8"))


@pytest.mark.parametrize(
    ("change", "why"),
    [
        (unmarked, "no line is marked"),
        (lambda lines: [unmarked(lines[:1])[0], *lines[1:]], "the hook, must be in it"),
        (lambda lines: [*lines[:-1], unmarked(lines[-1:])[0]], "the payoff that loops"),
        (lambda lines: longer(70, cut=10), "need 18-24 s; mark more lines"),
        (lambda lines: longer(70, cut=35), "need 18-24 s; mark fewer or shorter lines"),
    ],
)
def test_a_bad_short_version_goes_back(root, data, change, why):  # T100
    long_levers(root)
    good = longer(70)
    b, fake = brain(
        root,
        data,
        script_answer(narrated=False, lines=change(good)),
        script_answer(narrated=False, lines=good),
    )
    writers.script(b, IDEA, "001-vudka", DATE)
    assert why in fake.stdins[1]


def test_flow_brief_reaches_the_script_and_rework_prompts(root, data):
    b, fake = brain(root, data, script_answer())
    path = writers.script(b, IDEA, "001-vudka", DATE)
    assert "- Flow: Рядки читаються як зв'язне мовлення" in fake.stdins[0]
    b, fake = brain(root, data, script_answer())
    writers.rework(b, path, "жвавіше")
    assert "- Flow: Рядки читаються як зв'язне мовлення" in fake.stdins[0]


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


def test_flavour_yaml_holds_the_seasoning():
    assert RULES == writers.Rules(hero="opanas", hero_his_min=1, edge_max=2)


def test_flavour_yaml_refuses_the_old_shares(tmp_path):
    (tmp_path / "characters").mkdir()
    (tmp_path / "characters/flavour.yaml").write_text("hero: opanas\nhero_his: 0.6\n")
    with pytest.raises(ValueError, match="hero_his"):
        writers.rules(tmp_path)


def plain(who, n=1):
    return [{"who": who, "ua": f"Простий рядок {who} {k}."} for k in range(n)]


@pytest.mark.parametrize(
    "episode",
    [
        # one `his` line from Опанас and plain lines: passes (T79)
        {
            "hook": "Опанас біля тину.",
            "lines": flavoured("opanas", "his")["lines"] + plain("stepan", 2) + plain("opanas"),
        },
        # others free: all plain, all `his` or all folk is fine
        {
            "hook": "Опанас біля тину.",
            "lines": flavoured("opanas", "his")["lines"]
            + flavoured("stepan", *["his"] * 4)["lines"],
        },
        flavoured("stepan", *[f"folk:{S1}"] * 4),
        {"hook": "Степан біля тину.", "lines": plain("stepan", 3)},  # no Опанас, no need
    ],
)
def test_flavour_heroes_improvise(data, episode):
    assert writers.flavour_problems(episode, flavour.load(data), RULES) == []


@pytest.mark.parametrize(
    "episode",
    [
        {"hook": "Опанас біля тину.", "lines": plain("opanas", 2) + plain("stepan")},
        flavoured("opanas", *[f"folk:{S1}"] * 3),
    ],
)
def test_flavour_opanas_without_his_words_fails(data, episode):
    found = writers.flavour_problems(episode, flavour.load(data), RULES)
    assert any("opanas (his hero) has 0 lines built on his words" in p for p in found), found


def test_flavour_sunday_new_lines_skip_the_his_line(data):
    episode = {"hook": "Опанас біля тину.", "lines": plain("opanas", 2)}
    assert writers.flavour_problems(episode, flavour.load(data), RULES, hero_his=False) == []


def test_script_without_his_line_goes_back(root, data):
    off = script_answer(
        lines=[{"who": "opanas", "ua": f"Рядок {n}.", "flavour": f"folk:{S1}"} for n in range(4)]
    )
    b, fake = brain(root, data, off, script_answer())
    writers.script(b, IDEA, "001-vudka", DATE)
    assert "at least 1 of his lines is built on his words" in fake.stdins[0]
    assert "opanas (his hero) has 0 lines built on his words" in fake.stdins[1]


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


def test_review_returns_the_flow_mark_apart_from_the_total(root, data):
    path = write_episode(root)
    before = path.read_bytes()
    loose = verdict() | {"flow": {"mark": 0, "why": "рядки 2 і 3 стоять окремо"}}
    b, fake = brain(root, data, loose)
    result = writers.review(b, path)
    assert result["flow"]["mark"] == 0 and result["rubric"] == "flow/2"
    assert result["total"] == 85 and result["pass"] is True  # flow never moves the score
    assert "`flow`" in fake.stdins[0]
    saved = yaml.safe_load((path.parent / "review.yaml").read_text(encoding="utf-8"))
    assert saved["flow"]["mark"] == 0 and saved["rubric"] == "flow/2"
    assert path.read_bytes() == before  # the check never changes a hero's words


def test_review_judges_the_short_version_by_itself(root, data):  # T100
    path = write_episode(root, short=[1, 2, 3, 5])
    episode = yaml.safe_load(path.read_text("utf-8")) | {"short": [1, 2, 3, 5]}
    writers._write(root, episode)
    weak = verdict() | {"short": {"mark": 0, "why": "нема розв'язки"}}
    b, fake = brain(root, data, verdict(), weak)
    result = writers.review(b, path)
    assert "narrator: Так і спить з тих пір." in fake.stdins[0]
    assert "А корову хто доїтиме?" not in fake.stdins[0].split("Its short version")[1]
    assert "give `short`" in fake.stdins[1]
    assert result["pass"] is False and result["short"]["mark"] == 0
    assert result["total"] == 85  # the whole script's score stays its own


def test_a_mark_of_a_short_version_that_is_not_there_is_dropped(root, data):  # T100
    b, _ = brain(root, data, verdict() | {"short": {"mark": 0, "why": "немає"}})
    result = writers.review(b, write_episode(root))
    assert result["pass"] is True and "short" not in result


def test_review_schema_wants_the_flow_mark():
    schema = json.loads((REPO / "prompts" / "review.schema.json").read_text(encoding="utf-8"))
    assert "flow" in schema["required"]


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


@pytest.mark.parametrize(
    ("who", "ua", "bad"),
    [
        ("chort", "Не патякай, куме: народ вирішив.", True),
        ("hnidko", "Кумо, а де ж чорт?", True),
        ("hryts", "Куми, мир!", True),
        ("chort", "Опанасе, це ж кумедно!", False),
        ("stepan", "Куме Опанасе, тримай ключа.", False),
        ("odarka", "Ой, куме Степане, не підбивай його.", False),
        ("stepan", "Тримайте, кумо Одарко!", False),
        ("opanas", "Степане, куме, давай!", False),
        ("odarka", "Мій кум знає.", False),  # about Степан, not a call
        ("odarka", "Куми, вечеряти!", False),
        # T72 (his word 2026-12-18): in 019 Одарка's bare "куме" read as said to the чорт
        ("odarka", "А мир же, куме! Заліз на сало, а ще й кричиш «мало»?", True),
        ("stepan", "Куме, тримай ключа.", True),
        ("opanas", "Кумо, а де вечеря?", True),  # husband to wife
        ("odarka", "Кумо Одарко!", True),
        ("stepan", "Кумо Опанасе!", True),
        ("stepan", "Кумонько, не сердься.", True),
        ("stepan", "Кумонько Одарко, не сердься.", False),
    ],
)
def test_only_the_kums_say_kum(who, ua, bad):
    problems = writers.kin_problems({"lines": [{"who": who, "ua": ua}]})
    assert bool(problems) is bad


def test_a_bare_kum_call_names_the_kum_to_use():
    """T72: the writer is told the very words to put in, so its next answer can pass."""
    (problem,) = writers.kin_problems({"lines": [{"who": "odarka", "ua": "Мир, куме!"}]})
    assert "«куме Степане»" in problem and "lines[1]" in problem
    (problem,) = writers.kin_problems({"lines": [{"who": "stepan", "ua": "Ой, кумо!"}]})
    assert "«кумо Одарко»" in problem


@pytest.mark.shipped_style
def test_the_writer_sees_each_heros_own_poses():
    """T64: the writer is told the poses each hero's drawn rig has, so Гнідко gets no shrug."""
    root = Path(__file__).resolve().parents[1]
    block = writers.world_block(root)
    assert "Poses each hero can take" in block
    assert "- hnidko: idle, talking\n" in block
    assert "- opanas: idle, talking, point, shrug, laugh\n" in block


def test_the_narrator_tells_of_the_kum_and_is_no_hero():  # T78
    ep = {"lines": [{"who": "narrator", "ua": "Кум Степан несе драбину."}]}
    assert writers.kin_problems(ep) == []
    assert writers._who({"lines": [OPEN, {"who": "opanas", "ua": "Ну?"}, CLOSE]}) == ["opanas"]


def test_a_script_without_the_narrator_goes_back(root, data):
    b, fake = brain(root, data, script_answer(narrated=False), script_answer())
    writers.script(b, IDEA, "001-vudka", DATE)
    assert "the narrator opens the reel" in fake.stdins[1]
