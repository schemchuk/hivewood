"""How many heroes fit the stage (spec 3.4, F37, his word 2026-12-23).

No rule says who appears or when: "зняти правила коли і хто появляється, дати режисеру
повну свободу". The ideas, script, rework and week jobs pick the heroes the story needs from
the whole cast, on equal terms. The rules of before (the чорт and Гнідко in 3 of 4, Гриць
Якович in 4 of 6, Одарка always, the core heroes' mix; his words of 2026-12-04 and
2026-12-15) are lifted. What stays is the stage: the one-frame 2D stage fits at most
`max_on_stage` heroes (`growth.yaml` `cast.max_on_stage`), a limit of the stage, not a rule
of who. `kind` still says whether an episode has the чорт and/or Гнідко (an episode's
`political` flag).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

POLITICAL = ("chort", "hnidko")
KINDS = ("plain", "one", "both")


def kind(heroes: Iterable[str]) -> str:
    """`plain`, `one` or `both`: how many of the чорт and Гнідко are among `heroes`."""
    return KINDS[len(set(POLITICAL) & set(heroes))]


@dataclass(frozen=True)
class Stage:
    """At most `max_on_stage` heroes in an episode (the one-frame 2D stage fits 4,
    animation/src/Episode.tsx)."""

    max_on_stage: int = 4

    def problems(self, heroes: Iterable[str], where: str) -> list[str]:
        cast = set(heroes)
        if len(cast) <= self.max_on_stage:
            return []
        return [f"{where}: {len(cast)} heroes, at most {self.max_on_stage} on the stage"]

    def note(self) -> str:
        """What the writer jobs are told about who appears."""
        return (
            "Who appears is the story's choice (his word 2026-12-23, spec F37): pick the "
            "heroes the story needs from the whole cast, on equal terms: the village, the "
            "чорт and Гнідко, the apiary and the forest, guests of the jar. No hero must be "
            "in an episode and none must be out; political or plain is the story's choice. "
            f"At most {self.max_on_stage} heroes in an episode, so the stage is never "
            "crowded; fewer is welcome. Bring in only the heroes the story needs, each with "
            "at least one line."
        )
