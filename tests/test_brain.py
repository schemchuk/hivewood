import json
import os
import stat
from pathlib import Path

import pytest
from brain.claude import subprocess_runner

from hivewood.brain import (
    AUTH_MESSAGE,
    Brain,
    BrainAuthError,
    BrainError,
    Job,
    Run,
    his_words,
)

REPO = Path(__file__).resolve().parent.parent


def result(**fields):
    body = {"type": "result", "subtype": "success", "is_error": False, "result": ""}
    body.update(fields)
    return Run(0, json.dumps(body))


class Script:
    """A fake runner that answers with the next canned Run and records each call."""

    def __init__(self, *runs):
        self.runs = list(runs)
        self.calls = []

    def __call__(self, args, stdin, cwd, timeout):
        self.calls.append((list(args), stdin, cwd, timeout))
        run = self.runs.pop(0)
        if isinstance(run, Exception):
            raise run
        return run


def fake_claude(tmp_path: Path, body: str) -> Path:
    """An executable `claude` stand-in: a shell script that prints `body` or sleeps."""
    path = tmp_path / "claude"
    path.write_text(f"#!/bin/sh\ncat > /dev/null\n{body}\n", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


def ok_body(answer: dict) -> str:
    out = {"type": "result", "subtype": "success", "is_error": False, "result": ""}
    out["structured_output"] = answer
    return f"echo '{json.dumps(out)}'"


# --- a real subprocess with a fake claude: ok, bad JSON, timeout ------------------------


@pytest.mark.skipif(os.name == "nt", reason="shell script fake")
def test_fake_claude_ok(tmp_path):
    claude = fake_claude(tmp_path, ok_body({"text": "Мозок студії на місці."}))
    brain = Brain(root=REPO, claude=str(claude))
    assert brain.ask(Job("hello"), "Привіт") == {"text": "Мозок студії на місці."}


@pytest.mark.skipif(os.name == "nt", reason="shell script fake")
def test_fake_claude_bad_json(tmp_path):
    claude = fake_claude(tmp_path, "echo 'this is not json'")
    with pytest.raises(BrainError, match="hello: claude failed: this is not json"):
        Brain(root=REPO, claude=str(claude)).ask(Job("hello"), "Привіт")


@pytest.mark.skipif(os.name == "nt", reason="shell script fake")
def test_fake_claude_timeout(tmp_path):
    claude = fake_claude(tmp_path, "sleep 5")
    with pytest.raises(BrainError, match="did not answer in 1 s"):
        Brain(root=REPO, claude=str(claude)).ask(Job("hello", timeout=1), "Привіт")


def test_missing_claude_binary(tmp_path):
    with pytest.raises(BrainError, match="not installed"):
        subprocess_runner([str(tmp_path / "nope")], "", tmp_path, 5)


# --- arguments: narrow tools ----------------------------------------------------------


def test_read_only_job_gets_no_write_tools():
    args = Brain(root=REPO).args(Job("hello"), {"type": "object"})
    assert args[args.index("--tools") + 1] == "Read,Glob,Grep"
    assert args[args.index("--permission-mode") + 1] == "dontAsk"
    assert "--strict-mcp-config" in args and "--no-session-persistence" in args
    assert not any("Bash" in a or "Write" in a or "Edit" in a for a in args)


def test_writing_job_may_write_only_its_folder():
    args = Brain(root=REPO).args(Job("script", writes=("episodes/001-x",)), {})
    assert "Write(episodes/001-x/**)" in args and "Edit(episodes/001-x/**)" in args
    assert "Bash" not in args[args.index("--tools") + 1]


@pytest.mark.parametrize("folder", ["", "/", "../postpilot", "episodes/../.."])
def test_bad_write_folder_is_refused(folder):
    with pytest.raises(BrainError, match="bad write folder"):
        Brain(root=REPO).args(Job("script", writes=(folder,)), {})


def entry(root: Path, kind: str, entry_id: str, text: str) -> None:
    path = root / "entries" / kind / f"{entry_id}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nid: {entry_id}\nkind: {kind}\ntext: {text}\nheard_as: typed\n"
        "source:\n  project: hivewood\n  channel: session\n  at: '2026-11-29T10:00:00+02:00'\n"
        "status: new\ntags: []\n---\n",
        encoding="utf-8",
    )


def test_prompt_task_and_his_words_go_on_stdin(tmp_path):
    entry(tmp_path, "phrase", "01AAAAAAAAAAAAAAAAAAAAAAAA", "Гайда!")
    runner = Script(result(structured_output={"text": "ok"}))
    brain = Brain(root=REPO, runner=runner, data=tmp_path)
    brain.ask(Job("hello", voice=True), "Завдання")
    _, stdin, cwd, _ = runner.calls[0]
    assert stdin.startswith((REPO / "prompts/hello.md").read_text(encoding="utf-8").rstrip())
    assert "- [phrase] «Гайда!»" in stdin and stdin.rstrip().endswith("Завдання")
    assert cwd == REPO


def test_no_brain_on_the_machine(tmp_path):
    assert "not on this machine" in his_words(tmp_path / "none")


def test_missing_prompt_file():
    with pytest.raises(BrainError, match="missing prompt file"):
        Brain(root=REPO, runner=Script()).ask(Job("nope"), "x")


# --- answers --------------------------------------------------------------------------


def test_answer_off_schema_is_refused():
    runner = Script(result(structured_output={"text": ""}))
    with pytest.raises(BrainError, match="answer off the schema"):
        Brain(root=REPO, runner=runner).ask(Job("hello"), "x")


def test_logged_out_claude_gives_his_message():
    run = Run(1, json.dumps({"is_error": True, "result": "Invalid API key · Please run /login"}))
    with pytest.raises(BrainAuthError) as exc:
        Brain(root=REPO, runner=Script(run)).ask(Job("hello"), "x")
    assert str(exc.value) == AUTH_MESSAGE


# --- the validation loop (ADR 003, decision 3) ------------------------------------------


def good():
    return result(structured_output={"text": "добре"})


def bad():
    return result(structured_output={"text": "погано"})


def only_good(answer):
    return [] if answer["text"] == "добре" else ["text: must say добре"]


def test_valid_on_first_try():
    runner = Script(good())
    assert Brain(root=REPO, runner=runner).ask_valid(Job("hello"), "x", only_good)
    assert len(runner.calls) == 1


def test_errors_go_back_into_the_next_try():
    runner = Script(bad(), Run(0, "not json"), good())
    answer = Brain(root=REPO, runner=runner).ask_valid(Job("hello"), "Завдання", only_good)
    assert answer == {"text": "добре"}
    second, third = runner.calls[1][1], runner.calls[2][1]
    assert "- text: must say добре" in second
    assert "claude failed: not json" in third


def test_timeout_counts_as_a_failed_try():
    runner = Script(BrainError("claude did not answer in 1 s"), good())
    assert Brain(root=REPO, runner=runner).ask_valid(Job("hello"), "x", only_good)


def test_usage_limit_stops_at_once_without_alert():
    from brain.claude import ClaudeLimitError

    alerts = []
    runner = Script(ClaudeLimitError("hello: claude limit reached: resets 7pm"), good())
    brain = Brain(root=REPO, runner=runner, alert=alerts.append)
    with pytest.raises(ClaudeLimitError, match="resets 7pm"):
        brain.ask_valid(Job("hello"), "x", only_good)
    assert len(runner.calls) == 1
    assert alerts == []


def test_three_failures_alert_once_and_raise():
    alerts = []
    runner = Script(bad(), bad(), bad())
    brain = Brain(root=REPO, runner=runner, alert=alerts.append)
    with pytest.raises(BrainError, match="3 спроби не вдалися"):
        brain.ask_valid(Job("hello"), "x", only_good)
    assert len(runner.calls) == 3
    assert alerts == ["hello: 3 спроби не вдалися. Остання причина: text: must say добре"]


def test_logged_out_stops_at_once():
    alerts = []
    run = Run(1, json.dumps({"is_error": True, "result": "Please run /login"}))
    runner = Script(run, good())
    brain = Brain(root=REPO, runner=runner, alert=alerts.append)
    with pytest.raises(BrainAuthError):
        brain.ask_valid(Job("hello"), "x", only_good)
    assert len(runner.calls) == 1 and alerts == []
