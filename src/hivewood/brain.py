"""The brain: one `claude -p` run per job (ADR 003, task T04).

The runner itself is shared: `brain.claude` from Volodymyr's brain project
(repo `schemchuk/brain`, installed as the package `brain`). Hivewood adds only what
it needs on top:

- write scoping: a job reads anywhere in the repo and writes only to its own folders
  (one episode folder), never shell, network, MCP or git;
- his words with the prompt for jobs that write in his manner, read from the brain's data
  clone on this machine (`~/.local/share/brain`, `BRAIN_DATA` overrides), never copied into
  this public repo;
- `ask_valid`, the validation loop of ADR 003 decision 3 (up to 3 tries, the errors go back
  into the next try, an alert after the third failure).

The runner (how `claude` is started) is injectable; tests use recorded answers, so CI never
runs Claude.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from brain.claude import (
    Claude,
    ClaudeAuthError,
    ClaudeError,
    ClaudeLimitError,
    Run,
    Runner,
    subprocess_runner,
)
from brain.claude import Job as BrainJob

__all__ = [
    "AUTH_MESSAGE",
    "Brain",
    "BrainAuthError",
    "BrainError",
    "Job",
    "Run",
    "his_words",
]

PROMPTS = Path("prompts")
DEFAULT_DATA = Path("~/.local/share/brain")
MAX_TRIES = 3
READ_TOOLS = ("Read", "Glob", "Grep")
WRITE_TOOLS = ("Edit", "Write")
DEFAULT_TIMEOUT = 15 * 60  # seconds; a script job is a few minutes (architecture §5)
KINDS = ("phrase", "sentence", "note", "story")
STORY_LIMIT = 600  # characters of a story; the manner shows in the start

AUTH_MESSAGE = (
    "Claude Code на ноутбуці розлогінився, тож писати й розбирати я зараз не можу. "
    "Відкрий термінал, набери claude і зроби /login. Решта студії працює далі."
)

BrainError = ClaudeError


class BrainAuthError(ClaudeAuthError):
    """Claude Code is not logged in; the message speaks of the studio, not of the bot."""

    def __init__(self) -> None:
        RuntimeError.__init__(self, AUTH_MESSAGE)


@dataclass(frozen=True)
class Job:
    """A brain job: which prompt, which folders it may write to, how long it may take."""

    name: str
    writes: tuple[str, ...] = ()  # repo-relative folders, e.g. ("episodes/001-slug",)
    timeout: int = DEFAULT_TIMEOUT
    model: str | None = None  # None: Claude Code's default
    voice: bool = False  # send his words with the prompt: the job writes in his manner


def data_path() -> Path:
    return Path(os.environ.get("BRAIN_DATA") or DEFAULT_DATA).expanduser()


def _entry(path: Path) -> tuple[str, str] | None:
    """(kind, his text) of one entry file; None if it cannot be read."""
    try:
        _, head, _ = path.read_text(encoding="utf-8").split("---", 2)
        meta = yaml.safe_load(head)
    except (OSError, ValueError, yaml.YAMLError):
        return None
    if not isinstance(meta, dict) or not isinstance(meta.get("text"), str):
        return None
    return str(meta.get("kind", "")), meta["text"].strip()


def his_words(data: Path | None = None) -> str:
    """His words from the brain's data clone as a block for a prompt.

    Read straight from `entries/<kind>/*.md`: the installed `brain` package carries no
    entry schema, so its `Store` works only inside the brain repo.
    """
    root = data if data is not None else data_path()
    lines = []
    for kind in KINDS:
        for path in sorted((root / "entries" / kind).glob("*.md")):
            found = _entry(path)
            if found is None:
                continue
            text = found[1]
            if kind == "story" and len(text) > STORY_LIMIT:
                text = text[:STORY_LIMIT].rstrip() + " …"
            lines.append(f"- [{kind}] «{text}»")
    if not lines:
        return "(his brain is not on this machine; write plainly and warmly)"
    return "How Volodymyr speaks (his own words); write in this manner:\n\n" + "\n".join(lines)


class _Runner(Claude):
    """The shared runner with Hivewood's write scoping in `--allowedTools`."""

    writes: tuple[str, ...] = ()

    def args(self, job: BrainJob, schema: dict[str, Any]) -> list[str]:
        args = super().args(job, schema)
        if not self.writes:
            return args
        allowed = list(READ_TOOLS)
        for folder in self.writes:
            allowed += [f"Edit({folder}/**)", f"Write({folder}/**)"]
        at = args.index("--allowedTools") + 1
        end = at + len(job.tools)
        return [*args[:at], *allowed, *args[end:]]


class Brain:
    def __init__(
        self,
        root: Path = Path("."),
        runner: Runner = subprocess_runner,
        claude: str = "claude",
        data: Path | None = None,
        alert: Callable[[str], None] | None = None,
    ) -> None:
        self.root = root
        self.runner = runner
        self.claude = claude
        self.data = data
        self.alert = alert or (lambda _message: None)

    def _shared(self, job: Job) -> tuple[_Runner, BrainJob]:
        for folder in job.writes:
            clean = folder.strip("/")
            if not clean or ".." in Path(clean).parts:
                raise BrainError(f"job {job.name}: bad write folder {folder!r}")
        tools = READ_TOOLS + (WRITE_TOOLS if job.writes else ())
        runner = _Runner(
            prompts=self.root / PROMPTS, runner=self.runner, claude=self.claude, cwd=self.root
        )
        runner.writes = tuple(f.strip("/") for f in job.writes)
        return runner, BrainJob(job.name, tools=tools, timeout=job.timeout, model=job.model)

    def args(self, job: Job, schema: dict[str, Any] | None = None) -> list[str]:
        runner, shared = self._shared(job)
        return runner.args(shared, runner.schema(shared) if schema is None else schema)

    def ask(self, job: Job, task: str) -> dict[str, Any]:
        """Run the job with `task` (the idea, the edit ...); the answer, checked."""
        runner, shared = self._shared(job)
        if job.voice:
            task = f"{his_words(self.data)}\n\n---\n\n{task.strip()}"
        try:
            return runner.ask(shared, task)
        except ClaudeAuthError:
            raise BrainAuthError() from None

    def ask_valid(
        self,
        job: Job,
        task: str,
        validate: Callable[[dict[str, Any]], list[str]],
        tries: int = MAX_TRIES,
    ) -> dict[str, Any]:
        """`ask` until `validate` finds nothing; each retry gets the previous problems.

        A logged-out Claude or a reached usage limit stops at once (retrying cannot help).
        After the last failed try `alert` gets one message for Volodymyr and BrainError is
        raised.
        """
        problems: list[str] = []
        for _ in range(tries):
            prompt = task
            if problems:
                listed = "\n".join(f"- {p}" for p in problems)
                prompt = (
                    f"{task.strip()}\n\nThe previous answer was rejected. Fix these problems "
                    f"and answer again:\n{listed}"
                )
            try:
                answer = self.ask(job, prompt)
            except (BrainAuthError, ClaudeLimitError):
                raise  # a logged-out Claude or a reached usage limit: retrying now cannot help
            except BrainError as e:
                problems = [str(e)]
                continue
            problems = validate(answer)
            if not problems:
                return answer
        message = f"{job.name}: {tries} спроби не вдалися. Остання причина: {problems[0]}"
        self.alert(message)
        raise BrainError(message)


def smoke_test() -> None:
    """By hand, on the subscription: `python -m hivewood.brain`."""
    answer = Brain().ask(Job("hello", timeout=120), "Скажи, що мозок студії на місці.")
    print(answer)


if __name__ == "__main__":
    smoke_test()
