"""Who appears how often (spec 3.4, T30, his words 2026-12-04).

The чорт and Гнідко carry the political episodes. `growth.yaml` `political` says in how many
of every 4 episodes at least one of them appears, and in what share of those both appear
together; `regulars` says in how many of every N episodes a hero appears (Гриць Якович in 4
of 6). The code, not the model, counts the episodes already made and says what the next one
needs: its kind, `plain` (neither), `one` (exactly one of them) or `both`, and which regulars
must or must not be in it. `cast` keeps some heroes in every episode (Одарка) and lets the
core heroes (Опанас, Степан, Гриць Якович) leave the frame: never all of them, two at once
only in a set number of every 4 episodes, and holds at most `max_on_stage` heroes. A core
hero out of the frame for `away` episodes in a row comes back in the next one that has room
(his word 2026-12-15: Степан was out of six episodes of nine while Опанас stayed). The
ideas job is told; every idea must fit. A script keeps its idea's cast of these heroes, a
rework its episode's.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from hivewood.episode import EPISODE_FILE, NARRATOR

POLITICAL = ("chort", "hnidko")
KINDS = ("plain", "one", "both")
SAMPLE = "000-"  # the sample episode is not part of the show
WINDOW = 8  # political episodes looked back on for the together share


def kind(heroes: Iterable[str]) -> str:
    """`plain`, `one` or `both`: how many of the чорт and Гнідко are among `heroes`."""
    return KINDS[len(set(POLITICAL) & set(heroes))]


def made(root: Path) -> list[set[str]]:
    """The heroes of every episode made so far, oldest first (the sample left out)."""
    out = []
    for path in sorted((root / "episodes").glob(f"*/{EPISODE_FILE}")):
        if path.parent.name.startswith(SAMPLE):
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if data.get("format") == "long":
            continue  # the Sunday episode retells the week's reels (T68): not one of them
        lines = data.get("lines") or ()
        heard = {str(ln.get("who", "")) for ln in lines if isinstance(ln, dict)}
        out.append(heard - {NARRATOR})  # the narrator is nobody on stage (T78)
    return out


def next_kind(kinds: list[str], of_4: int, together: float) -> str:
    """The kind of the next episode after `kinds`.

    Political when fewer than `of_4` of the last 3 episodes were, so every 4 in a row hold
    `of_4` political ones. Then `both` while the political episodes of the last `WINDOW`
    have fewer together than `together` of them, counting the next one (rounded half up).
    """
    if sum(k != "plain" for k in kinds[-3:]) >= of_4:
        return "plain"
    political = [k for k in kinds if k != "plain"][-(WINDOW - 1) :]
    want = math.floor(together * (len(political) + 1) + 0.5)
    return "both" if political.count("both") < want else "one"


PLACES = {"plain": 0, "one": 1, "both": 2}  # stage places the чорт and Гнідко take


def room(rules: Cast, political: int) -> int:
    """Stage places left for the core heroes after the `always` ones and `political` of the
    чорт and Гнідко (no cap: as many as there are core heroes)."""
    if not rules.max_on_stage:
        return len(rules.core)
    return max(0, rules.max_on_stage - len(rules.always) - political)


def next_core_min(casts: list[set[str]], rules: Cast, next_kind: str) -> int:
    """How many of the core heroes the next episode needs at least: 1, or 2 when
    `two_out_of_4` of the last 3 episodes already had two of them out by choice. An episode
    with room for only one core hero (the чорт and Гнідко together) is not counted: there
    the stage leaves no choice. Never more than the stage has room for."""
    core = set(rules.core)
    if not core:
        return 0
    chosen = sum(
        len(core - c) >= 2 and room(rules, len(set(POLITICAL) & c)) >= 2 for c in casts[-3:]
    )
    want = 1 if chosen < rules.two_out_of_4 else 2
    return min(len(core), want, room(rules, PLACES[next_kind]))


def due_back(
    casts: list[set[str]], rules: Cast, upcoming: str, has: Iterable[str], regulars: Iterable[str]
) -> frozenset[str]:
    """Core heroes (not regulars, whom their own count brings) out of the last `away`
    episodes, the longest out first, as many as the stage has room for beside `has`."""
    if not rules.away or len(casts) < rules.away:
        return frozenset()
    taken = set(has)
    free = room(rules, PLACES[upcoming]) - len(rules.core & taken)
    away = [
        h
        for h in rules.core - taken - set(regulars)
        if all(h not in c for c in casts[-rules.away :])
    ]

    def out_for(hero: str) -> int:
        return next((n for n, c in enumerate(reversed(casts)) if hero in c), len(casts))

    away.sort(key=lambda h: (-out_for(h), h))
    return frozenset(away[: max(0, free)])


def next_regular(casts: list[set[str]], hero: str, times: int, of: int) -> bool:
    """Whether `hero` is in the next episode: yes while he is in fewer than `times` of the
    last `of - 1`, so every `of` in a row hold him `times` times."""
    return sum(hero in c for c in casts[-(of - 1) :] if of > 1) < times


@dataclass(frozen=True)
class Need:
    """What the next episode must be: its kind, the heroes in and out of it, and how many of
    the core heroes it holds at least."""

    kind: str
    has: frozenset[str] = field(default_factory=frozenset)
    lacks: frozenset[str] = field(default_factory=frozenset)
    core: frozenset[str] = field(default_factory=frozenset)
    core_min: int = 0
    max_on_stage: int = 0  # 0: no cap

    @classmethod
    def of(
        cls, heroes: Iterable[str], regulars: Iterable[str] = (), cast: Cast | None = None
    ) -> Need:
        """The need an existing cast already meets (a script keeps its idea's)."""
        got, regs = set(heroes), set(regulars)
        rules = cast or Cast()
        keep = regs | rules.always
        return cls(
            kind(got),
            frozenset(keep & got),
            frozenset(regs - got),
            rules.core,
            len(rules.core & got),
            rules.max_on_stage,
        )

    def problems(self, heroes: Iterable[str], where: str) -> list[str]:
        cast = set(heroes)
        out = []
        got = kind(cast)
        if got != self.kind:
            say = {"plain": "neither chort nor hnidko", "one": "exactly one of chort and hnidko"}
            want = say.get(self.kind, "both chort and hnidko")
            out.append(f"{where}: must have {want} (the mix), has {got}")
        out += [f"{where}: must have {h} (the mix)" for h in sorted(self.has - cast)]
        out += [f"{where}: must not have {h} (the mix)" for h in sorted(self.lacks & cast)]
        if len(self.core & cast) < self.core_min:
            names = ", ".join(sorted(self.core))
            out.append(f"{where}: must have at least {self.core_min} of {names} (the mix)")
        if self.max_on_stage and len(cast) > self.max_on_stage:
            out.append(
                f"{where}: {len(cast)} heroes, at most {self.max_on_stage} on stage (the mix)"
            )
        return out

    def note(self, of_4: int, together: float, regulars: dict[str, tuple[int, int]]) -> str:
        """What the ideas job is told about the next episode."""
        if self.kind == "plain":
            what = "plain village life: no idea has the чорт (`chort`) or Гнідко (`hnidko`)."
        elif self.kind == "one":
            what = (
                "political: every idea has exactly one of the чорт (`chort`) and Гнідко "
                "(`hnidko`), not both."
            )
        else:
            what = "political: every idea has the чорт (`chort`) and Гнідко (`hnidko`) together."
        rows = [f"The next episode is {what}"]
        rows += [f"Every idea has `{h}`." for h in sorted(self.has)]
        rows += [f"No idea has `{h}`." for h in sorted(self.lacks)]
        if self.core_min:
            names = ", ".join(f"`{h}`" for h in sorted(self.core))
            rows.append(
                f"Of {names}, every idea has at least {self.core_min}; usually one of them is "
                "out of the frame, two only rarely. Bring in only the heroes the joke needs, "
                "each with at least one line."
            )
        if self.max_on_stage:
            rows.append(
                f"At most {self.max_on_stage} heroes in an episode, so the stage is never "
                "crowded; vary their number from episode to episode, fewer is welcome."
            )
        why = [
            f"the чорт and/or Гнідко in {of_4} of every 4 episodes, both in {together:.0%} of those"
        ]
        why += [f"`{h}` in {t} of every {o}" for h, (t, o) in regulars.items()]
        return " ".join(rows) + f" (the show's mix, counted in code: {'; '.join(why)})"


@dataclass(frozen=True)
class Cast:
    """`growth.yaml` `cast`: heroes in every episode, and the core heroes who may be out."""

    always: frozenset[str] = field(default_factory=frozenset)
    core: frozenset[str] = field(default_factory=frozenset)
    two_out_of_4: int = 1
    max_on_stage: int = 4  # the one-frame 2D stage fits 4 (animation/src/Episode.tsx)
    away: int = 0  # a core hero out of this many episodes in a row comes back; 0: off


def next_need(
    casts: list[set[str]],
    of_4: int,
    together: float,
    regulars: dict[str, tuple[int, int]],
    cast: Cast | None = None,
) -> Need:
    """What the episode after `casts` must be."""
    rules = cast or Cast()
    want = {h: next_regular(casts, h, t, o) for h, (t, o) in regulars.items()}
    upcoming = next_kind([kind(c) for c in casts], of_4, together)
    has = frozenset(h for h, yes in want.items() if yes) | rules.always
    return Need(
        upcoming,
        has | due_back(casts, rules, upcoming, has, regulars),
        frozenset(h for h, yes in want.items() if not yes) - rules.always,
        rules.core,
        next_core_min(casts, rules, upcoming),
        rules.max_on_stage,
    )
