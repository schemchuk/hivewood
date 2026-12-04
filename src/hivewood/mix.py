"""Who appears how often (spec 3.4, T30, his words 2026-12-04).

The чорт and Гнідко carry the political episodes. `growth.yaml` `political` says in how many
of every 4 episodes at least one of them appears, and in what share of those both appear
together; `regulars` says in how many of every N episodes a hero appears (Гриць Якович in 4
of 6). The code, not the model, counts the episodes already made and says what the next one
needs: its kind, `plain` (neither), `one` (exactly one of them) or `both`, and which regulars
must or must not be in it. The ideas job is told; every idea must fit. A script keeps its
idea's cast of these heroes, a rework its episode's.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from hivewood.episode import EPISODE_FILE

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
        lines = data.get("lines") or ()
        out.append({str(ln.get("who", "")) for ln in lines if isinstance(ln, dict)})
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


def next_regular(casts: list[set[str]], hero: str, times: int, of: int) -> bool:
    """Whether `hero` is in the next episode: yes while he is in fewer than `times` of the
    last `of - 1`, so every `of` in a row hold him `times` times."""
    return sum(hero in c for c in casts[-(of - 1) :] if of > 1) < times


@dataclass(frozen=True)
class Need:
    """What the next episode must be: its kind and the regulars in and out of it."""

    kind: str
    has: frozenset[str] = field(default_factory=frozenset)
    lacks: frozenset[str] = field(default_factory=frozenset)

    @classmethod
    def of(cls, heroes: Iterable[str], regulars: Iterable[str] = ()) -> Need:
        """The need an existing cast already meets (a script keeps its idea's)."""
        cast, regs = set(heroes), set(regulars)
        return cls(kind(cast), frozenset(regs & cast), frozenset(regs - cast))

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
        why = [
            f"the чорт and/or Гнідко in {of_4} of every 4 episodes, both in {together:.0%} of those"
        ]
        why += [f"`{h}` in {t} of every {o}" for h, (t, o) in regulars.items()]
        return " ".join(rows) + f" (the show's mix, counted in code: {'; '.join(why)})"


def next_need(
    casts: list[set[str]], of_4: int, together: float, regulars: dict[str, tuple[int, int]]
) -> Need:
    """What the episode after `casts` must be."""
    want = {h: next_regular(casts, h, t, o) for h, (t, o) in regulars.items()}
    return Need(
        next_kind([kind(c) for c in casts], of_4, together),
        frozenset(h for h, yes in want.items() if yes),
        frozenset(h for h, yes in want.items() if not yes),
    )
