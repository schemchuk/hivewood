import datetime as dt
import json
import shutil
from pathlib import Path

import pytest
import yaml
from brain import flavour

from hivewood import mix, writers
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


def test_ideas_of_another_kind_than_the_mix_asks_go_back(root, data):
    made(root, PLAIN, PLAIN, PLAIN)  # no political one lately, none together, no Гриць
    one = IDEA | {"heroes": CHORT}
    b, fake = brain(root, data, {"ideas": [IDEA, one, TOGETHER]}, {"ideas": [TOGETHER] * 3})
    found = writers.ideas(b, root / "research" / SNAPSHOT.name)
    assert all(set(i["heroes"]) >= {"chort", "hnidko"} for i in found)
    assert "every idea has the чорт (`chort`) and Гнідко (`hnidko`) together" in fake.stdins[0]
    assert "Every idea has `hryts`." in fake.stdins[0]
    assert "`hryts` in 4 of every 6" in fake.stdins[0]
    assert "idea 1: must have both chort and hnidko (the mix), has plain" in fake.stdins[1]
    assert "idea 1: must have hryts (the mix)" in fake.stdins[1]
    assert "idea 2: must have both chort and hnidko (the mix), has one" in fake.stdins[1]
    assert "idea 3:" not in fake.stdins[1]


@pytest.mark.parametrize(
    ("kinds", "want"),
    [
        ([], "both"),
        (["plain", "plain", "plain"], "both"),
        (["one", "plain", "plain", "plain", "plain"], "both"),  # the repo on 2026-12-04
        (["both"], "one"),
        (["both", "one"], "both"),
        (["both", "one", "both"], "plain"),
        (["one", "both", "plain"], "both"),  # 1 of 2 together, the next makes it 2 of 4
        (["both", "one", "plain"], "both"),
    ],
)
def test_next_kind_keeps_three_of_four_and_half_together(kinds, want):
    assert mix.next_kind(kinds, 3, 0.5) == want


def test_long_run_holds_the_mix():
    kinds: list[str] = []
    for _ in range(40):
        kinds.append(mix.next_kind(kinds, 3, 0.5))
    for at in range(len(kinds) - 3):
        assert sum(k != "plain" for k in kinds[at : at + 4]) == 3
    political = [k for k in kinds if k != "plain"]
    assert political.count("both") == len(political) // 2


def test_other_levers_of_the_mix():
    assert mix.next_kind(["both"] * 5, 4, 0.5) == "one"
    assert mix.next_kind([], 0, 0.5) == "plain"
    assert mix.next_kind(["plain"] * 3, 1, 0) == "one"
    assert mix.next_kind(["plain"] * 3, 1, 1) == "both"


def test_regular_in_four_of_six():
    casts: list[set[str]] = []
    for _ in range(30):
        casts.append({"hryts"} if mix.next_regular(casts, "hryts", 4, 6) else set())
    for at in range(len(casts) - 5):
        assert sum("hryts" in c for c in casts[at : at + 6]) == 4
    assert mix.next_regular([{"hryts"}] * 4 + [set()], "hryts", 4, 6) is False
    assert mix.next_regular([set()] * 5, "hryts", 4, 6) is True


def test_need_of_a_cast_keeps_its_regulars():
    need = mix.Need.of(["opanas", "hryts"], ["hryts"])
    assert need.problems(["opanas", "hryts", "stepan"], "lines") == []
    assert need.problems(["opanas", "stepan"], "lines") == ["lines: must have hryts (the mix)"]
    bare = mix.Need.of(["opanas"], ["hryts"])
    assert bare.problems(["hryts"], "lines") == ["lines: must not have hryts (the mix)"]


CAST = mix.Cast(frozenset({"odarka"}), frozenset({"opanas", "stepan", "hryts"}), 1)


def test_odarka_always_and_two_core_out_only_once_in_four():
    two_out = {"odarka", "opanas"}
    need = mix.next_need([{"odarka", "opanas", "stepan"}] * 3, 3, 0.5, {}, CAST)
    assert "odarka" in need.has and need.core_min == 1
    assert need.problems({"opanas", "chort", "hnidko"}, "idea 1") == [
        "idea 1: must have odarka (the mix)"
    ]
    assert need.problems({"odarka", "chort", "hnidko"}, "idea 1") == [
        "idea 1: must have at least 1 of hryts, opanas, stepan (the mix)"
    ]
    full = {"odarka", "opanas", "stepan"}
    forced = {"odarka", "chort", "hnidko", "opanas"}  # not counted: no room for two
    after = mix.next_need([forced, two_out, full], 3, 0.5, {}, CAST)
    assert (after.kind, after.core_min) == ("one", 2)
    assert after.problems({"odarka", "opanas", "chort"}, "x") == [
        "x: must have at least 2 of hryts, opanas, stepan (the mix)"
    ]
    assert mix.next_need([two_out] + [{"opanas", "stepan"}] * 3, 3, 0.5, {}, CAST).core_min == 1


def test_repo_mix_is_always_possible():
    """His levers together: Одарка, at least one core hero, the political kind, Гриць, and
    never more than 4 on stage; the number of heroes varies."""
    casts: list[set[str]] = []
    for n in range(60):
        need = mix.next_need(casts, 3, 0.5, {"hryts": (4, 6)}, CAST)
        pick = set(need.has)
        pick |= {"both": {"chort", "hnidko"}, "one": {"chort"}, "plain": set()}[need.kind]
        want = need.core_min + (n % 2)  # one more core hero every other time, if room
        for hero in ("opanas", "stepan"):
            if len(CAST.core & pick) < want and len(pick) < 4:
                pick.add(hero)
        assert need.problems(pick, "e") == [], (n, need, pick)
        casts.append(pick)
    assert all("odarka" in c and len(c) <= 4 for c in casts)
    assert len({len(c) for c in casts}) >= 2


def test_stage_cap_and_forced_two_out():
    both = {"odarka", "chort", "hnidko", "opanas"}  # only one core hero fits
    need = mix.next_need([both, both, both], 4, 1, {}, CAST)
    assert need.kind == "both" and need.core_min == 1  # forced two-out is not counted
    assert need.problems({"odarka", "chort", "hnidko", "opanas", "stepan"}, "x") == [
        "x: 5 heroes, at most 4 on stage (the mix)"
    ]
    chosen = {"odarka", "opanas"}  # two out with room for more
    assert mix.next_need([chosen], 3, 0.5, {}, CAST).core_min == 1  # kind both: room 1
    assert mix.next_need([chosen, set(), set()], 0, 0.5, {}, CAST).core_min == 2


def test_made_counts_lines_and_skips_the_sample(root):
    made(root, PLAIN, BOTH)
    sample = root / "episodes" / "000-sample" / "episode.yaml"
    sample.parent.mkdir()
    sample.write_text(yaml.safe_dump({"lines": [{"who": "chort"}]}), "utf-8")
    assert mix.made(root) == [set(PLAIN), set(BOTH)]


def test_script_keeps_the_ideas_political_heroes(root, data):
    b, fake = brain(
        root,
        data,
        script_answer(),
        script_answer(
            political=True,
            lines=[
                {"who": "chort", "ua": "Маю вигідну пропозицію, Опанасе.", "flavour": "his"},
                {"who": "hnidko", "ua": "Іго-го.", "flavour": f"folk:{S1}"},
                {"who": "hryts", "ua": "Ой, не кажи гоп, чорте!"},
                {"who": "odarka", "ua": "А я чорту вірю."},
            ],
        ),
    )
    path = writers.script(b, TOGETHER, "001-vudka", DATE)
    assert "lines: must have both chort and hnidko (the mix), has plain" in fake.stdins[1]
    assert mix.made(root) == [set(TOGETHER["heroes"])] and path.is_file()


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
    (root / "growth.yaml").write_text(yaml.safe_dump(levers, allow_unicode=True), "utf-8")
    b, fake = brain(root, data, script_answer())
    writers.script(b, IDEA, "001-vudka", DATE)
    assert "Aims for now" not in fake.stdins[0]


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


BACK = mix.Cast(frozenset({"odarka"}), frozenset({"opanas", "stepan", "hryts"}), 1, 4, 2)


def test_a_core_hero_out_of_two_episodes_comes_back():
    """His word 2026-12-15: Степан was out of six of nine episodes while Опанас stayed."""
    no_stepan = {"odarka", "opanas", "chort"}
    need = mix.next_need([no_stepan, no_stepan], 0, 0.5, {}, BACK)
    assert "stepan" in need.has
    assert need.problems({"odarka", "opanas", "hryts"}, "x") == ["x: must have stepan (the mix)"]
    assert "stepan" not in mix.next_need([no_stepan], 0, 0.5, {}, BACK).has  # one is fine
    both = {"odarka", "chort", "hnidko", "opanas"}  # room for one core hero only
    need = mix.next_need([both, both], 3, 1, {"hryts": (4, 6)}, BACK)
    assert need.kind == "both" and "hryts" in need.has and "stepan" not in need.has
    longest = mix.next_need([{"odarka"}, {"odarka", "hryts"}, {"odarka"}], 0, 0.5, {}, BACK)
    assert {"opanas", "stepan"} <= longest.has  # two are out, the plain stage fits both


def test_the_writer_keeps_opanas_and_stepan_level():
    casts: list[set[str]] = []
    for _ in range(60):
        need = mix.next_need(casts, 3, 0.5, {"hryts": (4, 6)}, BACK)
        pick = (
            set(need.has)
            | {"both": {"chort", "hnidko"}, "one": {"chort"}, "plain": set()}[need.kind]
        )
        for hero in ("opanas", "stepan"):  # a writer who reaches for Опанас first
            if len(BACK.core & pick) < need.core_min and len(pick) < 4:
                pick.add(hero)
        assert need.problems(pick, "e") == []
        casts.append(pick)
    assert sum("stepan" in c for c in casts) >= 15
    assert all(any("stepan" in c for c in casts[at : at + 4]) for at in range(len(casts) - 3))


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
