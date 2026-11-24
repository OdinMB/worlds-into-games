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
- the fake's own: a grave entry needs a target with a cost that may fire now, which the fake
  writes as crossing in the same turn, so the server's grave rule keeps it; and, as a fair judge
  by the eval's own tables (`evals.crossings`), a cost that crosses with the thing it acts
  through carried forward, and at a line only the met ask opens, the ask the fake plans already
  met (the grave itself meets nothing), so a dry run holds no crossing the tables doubt;
- the fake's own, for the ask (`ConsequenceEntry.ask`): it plans the ask met from the first turn
  that keeps a good, unless the price of the ask unmet at the end was kept before; so an entry
  that needs the ask met is legal unless that price was kept, and the price only while the ask is
  not met. The server checks the turns' recorded ask, which the fake writes from this plan
  (`ask_met_after`).

The ledger also says which costs may fire for a member now: their liability sources, without
`spent` once a kept `rest` made them fresh (`PickStanding.rested_in`).
"""

import random
from collections.abc import Sequence
from dataclasses import dataclass

from narrative_rogue.arbiter.consequences import PickStanding
from narrative_rogue.arbiter.encounter import SPENT, Encounter
from narrative_rogue.content.models import ConsequenceEntry
from narrative_rogue.evals.crossings import lacks_means, line_needs_the_ask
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
        self._ask_met = False
        self._unmet_price_kept = False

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
        if not self._ask_allows(entry):
            return ()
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

    def crossing_costs(self, member: str) -> tuple[str, ...]:
        """The costs that may fire for a forward member now and that the eval's tables would let
        cross the forbids, sorted: those with the thing they act through carried forward."""
        return tuple(
            cost for cost in self.costs(member) if not lacks_means(cost, self._encounter)
        )

    def ask_met_after(self, pick: FakePick | None) -> bool:
        """Whether the ask stands met in the turn that ends with `pick`: met from the first good
        pick on, unless the price of the ask unmet at the end was kept."""
        if self._unmet_price_kept:
            return False
        return self._ask_met or (pick is not None and pick.kind is PickKind.good)

    def keep(self, pick: FakePick | None) -> None:
        """Record a turn's pick (None: the turn ended with none) before the next turn chooses."""
        self._turns += 1
        self._ask_met = self.ask_met_after(pick)
        if pick is not None:
            self._standing.keep(pick.entry, pick.target, self._turns)
            self._unmet_price_kept |= pick.entry.ask == "unmet-at-end"

    def _ask_allows(self, entry: ConsequenceEntry) -> bool:
        """Whether the ask the fake plans lets this entry stand: one that needs the ask met
        unless the price of it unmet was kept, that price only while the ask is not met."""
        match entry.ask:
            case "met":
                return not self._unmet_price_kept
            case "unmet-at-end":
                return not self._ask_met
            case _:
                return True

    def _named(self, token: str) -> list[ConsequenceEntry]:
        """The entries a token names: every entry of a kind, or the one entry of an id."""
        if token in KIND_ORDER:
            return [e for e in self._encounter.consequences if PickKind(e.severity) == token]
        entry = self._encounter.consequence(token)
        return [entry] if entry is not None else []

    def _can_cause(self, entry: ConsequenceEntry, target: str | None) -> bool:
        """Whether the fake can give this pick the cause the grave rule needs, as a fair judge:
        any pick but a grave one, or a grave one on a target with a cost that may cross the
        forbids now (`crossing_costs`), at a line only the met ask opens once the ask is met."""
        if entry.severity != "grave":
            return True
        if line_needs_the_ask(self._encounter) and not self._ask_met:
            return False
        return target is not None and bool(self.crossing_costs(target))
