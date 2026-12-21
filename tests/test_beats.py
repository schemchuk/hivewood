import copy
import json
import shutil
import subprocess
from pathlib import Path

import jsonschema
import pytest
import yaml

from hivewood import beats
from hivewood.brain import Brain, BrainError, Run
from hivewood.cli import main

REPO = Path(__file__).resolve().parent.parent
EPISODE = REPO / "episodes" / "002-20261201" / "episode.yaml"
# Copy of the director's contract (schemchuk/director schema/script.v1.json at 8791f28).
SCHEMA = json.loads((REPO / "tests/fixtures/director/script.v1.json").read_text("utf-8"))
# A recorded answer of the `beats` job for reel 002.
RECORDED = json.loads((REPO / "tests/fixtures/beats/002-20261201.json").read_text("utf-8"))


def answer(data):
    body = {"type": "result", "subtype": "success", "is_error": False, "result": ""}
    return Run(0, json.dumps(body | {"structured_output": data}))


class Fake:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.stdins = []

    def __call__(self, args, stdin, cwd, timeout):
        self.stdins.append(stdin)
        return answer(self.answers.pop(0))


@pytest.fixture
def root(tmp_path):
    repo = tmp_path / "repo"
    for part in ("characters", "scenes", "sounds", "prompts"):
        shutil.copytree(REPO / part, repo / part)
    shutil.copy(REPO / "tests/fixtures/growth.yaml", repo / "growth.yaml")
    (repo / "episodes" / "002-20261201").mkdir(parents=True)
    shutil.copy(EPISODE, repo / "episodes" / "002-20261201" / "episode.yaml")
    return repo


def episode():
    return yaml.safe_load(EPISODE.read_text(encoding="utf-8"))


def run(root, *answers):
    fake = Fake(*answers)
    path = beats.write(Brain(root=root, runner=fake), root / "episodes/002-20261201/episode.yaml")
    return path, fake


def all_lines(doc):
    return [e for b in doc["beats"] for e in b["events"] if e["kind"] == "line"]


def test_recorded_answer_becomes_a_valid_script(root):
    path, fake = run(root, RECORDED)
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert path == root / "out/002-20261201/script.v1.json"
    jsonschema.validate(doc, SCHEMA)
    assert len(fake.stdins) == 1
    ep = episode()
    lines = all_lines(doc)
    assert [ln["id"] for ln in lines] == [f"l{i}" for i in range(len(ep["lines"]))]
    assert [ln["text"] for ln in lines] == [ln["ua"].strip() for ln in ep["lines"]]
    assert [ln["speaker"] for ln in lines] == [ln["who"] for ln in ep["lines"]]
    assert doc["beats"][0]["role"] == "hook"
    payoffs = [e for b in doc["beats"] for e in b["events"] if e.get("payoff")]
    assert payoffs and all(e["kind"] == "action" for e in payoffs)
    assert {c["id"] for c in doc["cast"]} == {"opanas", "stepan", "odarka"}
    assert doc["target"] == {"length_s": 14.0, "format": {"aspect": "9:16"}}
    assert "гараж" in doc["context"]


def test_the_job_is_told_the_lines_numbered(root):
    _, fake = run(root, RECORDED)
    told = fake.stdins[0]
    assert "0. opanas (point): Швидше, куме, бо пенальті!" in told
    assert "- odarka: Одарка" in told


def test_line_text_never_comes_from_the_answer(root):
    bad = copy.deepcopy(RECORDED)
    first = next(e for e in bad["beats"][0]["events"] if e["kind"] == "line")
    first["text"] = "Чужі слова"
    path, fake = run(root, bad, RECORDED)
    assert len(fake.stdins) == 2
    assert "Чужі слова" not in path.read_text(encoding="utf-8")


def lines_of(answer):
    return [e for b in answer["beats"] for e in b["events"] if e["kind"] == "line"]


@pytest.mark.parametrize("break_it", ["missing", "repeated", "reordered"])
def test_a_wrong_set_of_lines_goes_back(root, break_it):
    bad = copy.deepcopy(RECORDED)
    events = lines_of(bad)
    if break_it == "missing":
        for b in bad["beats"]:
            b["events"] = [e for e in b["events"] if e is not events[-1]]
    elif break_it == "repeated":
        events[-1]["line"] = events[-2]["line"]
    else:
        events[0]["line"], events[1]["line"] = events[1]["line"], events[0]["line"]
    _, fake = run(root, bad, RECORDED)
    assert len(fake.stdins) == 2
    assert "use every line once" in fake.stdins[1]


def test_unknown_hero_goes_back(root):
    bad = copy.deepcopy(RECORDED)
    action = next(e for b in bad["beats"] for e in b["events"] if e["kind"] == "action")
    action["who"] = ["vasyl"]
    _, fake = run(root, bad, RECORDED)
    assert "unknown hero 'vasyl'" in fake.stdins[1]


def test_no_payoff_goes_back(root):
    bad = copy.deepcopy(RECORDED)
    for b in bad["beats"]:
        for e in b["events"]:
            e.pop("payoff", None)
    _, fake = run(root, bad, RECORDED)
    assert "payoff: true" in fake.stdins[1]


def test_first_beat_must_be_the_hook(root):
    bad = copy.deepcopy(RECORDED)
    bad["beats"][0]["role"] = "setup"
    _, fake = run(root, bad, RECORDED)
    assert "role hook" in fake.stdins[1]


def test_three_bad_answers_fail(root):
    bad = copy.deepcopy(RECORDED)
    bad["beats"][0]["role"] = "setup"
    with pytest.raises(BrainError):
        run(root, bad, bad, bad)
    assert not (root / "out/002-20261201/script.v1.json").exists()


def test_director_validate_skips_without_a_live_clone(tmp_path, monkeypatch):
    monkeypatch.setenv("DIRECTOR_HOME", str(tmp_path / "nowhere"))
    assert beats.director_validate(tmp_path / "x.json") is None


def test_director_validate_runs_the_clone(tmp_path, monkeypatch):
    home = tmp_path / "director"
    home.mkdir()
    (home / "pyproject.toml").write_text("", encoding="utf-8")
    monkeypatch.setenv("DIRECTOR_HOME", str(home))
    monkeypatch.setattr(beats.shutil, "which", lambda _name: "/usr/bin/uv")
    calls = []

    def fake_run(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, "ok script/v1\n", "")

    monkeypatch.setattr(beats.subprocess, "run", fake_run)
    assert beats.director_validate(tmp_path / "x.json") == (True, "ok script/v1")
    assert calls[0][-4:-1] == ["director", "validate", "script"]
    assert "--project" in calls[0] and str(home) in calls[0]


def test_cli_writes_the_file(root, monkeypatch, capsys):
    import hivewood.brain

    monkeypatch.setattr(beats, "director_validate", lambda _path: (False, "bad script"))
    monkeypatch.setattr(
        hivewood.brain, "Brain", lambda root: Brain(root=root, runner=Fake(RECORDED))
    )
    code = main(["beats", str(root / "episodes/002-20261201"), "--root", str(root)])
    out = capsys.readouterr()
    assert code == 1  # the director's check decides
    assert "script.v1.json" in out.out
    assert "bad script" in out.err
    assert (root / "out/002-20261201/script.v1.json").exists()


# --- T29b: voiced line lengths from the timeline -----------------------------------------

TIMELINE = REPO / "tests/fixtures/beats/002-20261201.timeline.json"


def test_a_fresh_timeline_gives_line_lengths(root):
    out = root / "out/002-20261201"
    out.mkdir(parents=True)
    shutil.copy(TIMELINE, out / "timeline.json")
    path, _ = run(root, RECORDED)
    doc = json.loads(path.read_text(encoding="utf-8"))
    jsonschema.validate(doc, SCHEMA)
    assert doc["contract"] == "script/v1.1"
    assert doc["target"]["length_s"] == 17.5
    lengths = {ln["id"]: ln["length_s"] for ln in all_lines(doc)}
    assert lengths == {"l0": 2.1, "l1": 2.87, "l2": 1.8, "l3": 3.03, "l4": 2.63, "l5": 2.23}


def test_a_stale_timeline_is_ignored(root):
    stale = json.loads(TIMELINE.read_text(encoding="utf-8"))
    stale["lines"][0]["text"] = "Інші слова"
    out = root / "out/002-20261201"
    out.mkdir(parents=True)
    (out / "timeline.json").write_text(json.dumps(stale, ensure_ascii=False), "utf-8")
    path, _ = run(root, RECORDED)
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc["contract"] == "script/v1"
    assert doc["target"]["length_s"] == 14.0
    assert all("length_s" not in ln for ln in all_lines(doc))


def test_comings_and_goings_become_actions_around_their_lines(root):
    path = root / "episodes/002-20261201/episode.yaml"
    ep = episode()
    ep["lines"][3]["exit"] = True  # odarka's last line: she leaves after it
    ep["lines"][4]["enter"] = True  # stepan's only line: he comes in before it
    path.write_text(yaml.safe_dump(ep, allow_unicode=True, sort_keys=False), encoding="utf-8")
    out, fake = run(root, RECORDED)
    assert "3. odarka (" in fake.stdins[0] and "[walks out after]" in fake.stdins[0]
    assert "[walks in first]" in fake.stdins[0]
    doc = json.loads(out.read_text(encoding="utf-8"))
    jsonschema.validate(doc, SCHEMA)
    events = [e for b in doc["beats"] for e in b["events"]]
    ids = [e.get("id") for e in events]
    gone = events[ids.index("l3") + 1]
    came = events[ids.index("l4") - 1]
    assert gone["kind"] == "action" and gone["who"] == ["odarka"] and "іде геть" in gone["text"]
    assert came["kind"] == "action" and came["who"] == ["stepan"] and "заходить" in came["text"]
    assert len(set(ids)) == len(ids)  # action ids stay unique


def test_the_plan_never_draws_the_narrator():  # T78
    from hivewood.beats import voice_over

    doc = {
        "shots": [
            {
                "id": "s1",
                "frame": [
                    {"who": "narrator", "where": "center"},
                    {"who": "opanas", "where": "left"},
                ],
                "moves": [{"who": "narrator", "move": "walk"}],
            },
            {"id": "s2", "frame": [{"who": "opanas", "where": "center"}]},
        ]
    }
    shots = voice_over(doc)["shots"]
    assert shots[0]["frame"][0] == {"who": "narrator", "where": "off_screen"}
    assert shots[0]["frame"][1]["where"] == "left"
    assert "moves" not in shots[0]
    assert shots[1]["frame"] == [{"who": "opanas", "where": "center"}]
