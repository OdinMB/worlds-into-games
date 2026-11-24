"""How the fake arbiter ends each turn: with a pick the turn's expectation accepts and the server
would keep after the earlier turns' picks, or with none.

`PickLedger.choose` goes through the turn's tokens in a seeded order and takes the first that has a
legal pick: an id token its entry, if legal now; a kind token a legal entry of that kind, chosen by
seed; `none` always. With no legal token the turn ends with none. The target is chosen by seed
among the legal ones.

"Legal now" is what `arbiter.enforce` and `arbiter.consequences` let stand, so that an episode the
fake writes passes `enforce` with no correction. The ledger asks the server for all of it but one
rule, so a rule retuned there reaches the fake too:

- the target is one `Encounter.targets_for` allows; a caravan entry takes none;
- the server's `PickStanding`, kept with the fake's own earlier picks, refuses nothing: once per
  encounter and the wound caps;
- the fake's own: a grave entry needs a target with a cost that can fire, which the fake writes
  as crossing the forbids in the same turn (`costs`), so the server's grave rule keeps it.

The ledger also says which costs may fire for a member now: their liability sources, without
`spent` once a kept `rest` made them fresh (`PickStanding.rested_in`).
"""

import random
from collections.abc import Sequence
from dataclasses import dataclass

from narrative_rogue.arbiter.consequences import PickStanding
from narrative_rogue.arbiter.encounter import SPENT, Encounter
from narrative_rogue.content.models import ConsequenceEntry
from narrative_rogue.evals.picks import KIND_ORDER, PickKind, TurnExpectation

__all__ = ["FakePick", "PickLedger"]

# The fake spends nothing on the ask (`evals.fake_episode`), so every carried item may be lost.
_NOTHING_SPENT: frozenset[str] = frozenset()


@dataclass(frozen=True)
class FakePick:
    """A turn's pick: the entry, and what it falls on (None for an entry on the caravan)."""

    entry: ConsequenceEntry
    target: str | None

    @property
    def kind(self) -> PickKind:
        return PickKind(self.entry.severity)


class PickLedger:
    """The fake's picks so far, kept on the server's own `PickStanding`, and the picks still
    legal from it."""

    def __init__(self, encounter: Encounter) -> None:
        self._encounter = encounter
        self._standing = PickStanding(encounter)
        self._turns = 0

    def choose(self, expectation: TurnExpectation, rng: random.Random) -> FakePick | None:
        """The first of the turn's tokens, in a seeded order, with a legal pick, as that pick;
        None for `none`, or when no token has one."""
        tokens = list(dict.fromkeys(expectation.tokens))
        rng.shuffle(tokens)
        for token in tokens:
            if token == PickKind.none:
                return None
            options = [entry for entry in self._named(token) if self.targets(entry)]
            if options:
                entry = rng.choice(options)
                return FakePick(entry=entry, target=rng.choice(self.targets(entry)))
        return None

    def targets(self, entry: ConsequenceEntry) -> tuple[str | None, ...]:
        """Every target the entry may fall on now, sorted; (None,) for a caravan entry the server
        would keep; empty when the entry may not be picked."""
        candidates: Sequence[str | None] = (
            (None,)
            if entry.falls_on == "caravan"
            else sorted(self._encounter.targets_for(entry, _NOTHING_SPENT))
        )
        return tuple(
            target
            for target in candidates
            if self._standing.refusal(entry, target) is None and self._can_cause(entry, target)
        )

    def costs(self, member: str) -> tuple[str, ...]:
        """The costs that may fire for a forward member now, sorted: their liability sources, less
        `spent` once a kept rest has made them fresh."""
        sources = self._encounter.liability_sources(member)
        if self._standing.rested_in(member) is not None:
            sources -= {SPENT}
        return tuple(sorted(sources))

    def keep(self, pick: FakePick | None) -> None:
        """Record a turn's pick (None: the turn ended with none) before the next turn chooses."""
        self._turns += 1
        if pick is not None:
            self._standing.keep(pick.entry, pick.target, self._turns)

    def _named(self, token: str) -> list[ConsequenceEntry]:
        """The entries a token names: every entry of a kind, or the one entry of an id."""
        if token in KIND_ORDER:
            return [e for e in self._encounter.consequences if PickKind(e.severity) == token]
        entry = self._encounter.consequence(token)
        return [entry] if entry is not None else []

    def _can_cause(self, entry: ConsequenceEntry, target: str | None) -> bool:
        """Whether the fake can give this pick the cause the grave rule needs: any pick but a grave
        one, or a grave one on a target with a cost that can fire."""
        return entry.severity != "grave" or (target is not None and bool(self.costs(target)))
