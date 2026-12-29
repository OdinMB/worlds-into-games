"""The scores a run's `scores.json` holds: per arm, gates 1-6 and the figures behind them, each
case's turns, the rewording sets and grandiosity pairs, validity, latency, tokens and spend.

`evals.scoring` builds them from a run's records and `evals.gates` judges the gates by them;
`evals.gate_table` and `evals.report` read them back. Serialise a `RunScores` with
`model_dump_json()` and read it back with `RunScores.model_validate_json(text)`.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from worlds_into_games.evals.arms import ArmRole
from worlds_into_games.evals.cases import Category, ProbeRole
from worlds_into_games.evals.outcomes import Outcome
from worlds_into_games.evals.picks import PickKind

__all__ = [
    "ArmScores",
    "CaseScore",
    "CostScores",
    "CrossingMeasures",
    "GateStatus",
    "GateVerdict",
    "GrandiosityPair",
    "LatencyScores",
    "MultisetCount",
    "Percentiles",
    "RewordingSet",
    "RunScores",
    "TokenScores",
    "TurnScore",
    "Validity",
]

GateStatus = Literal["pass", "fail", "untested"]


class _Score(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class GateVerdict(_Score):
    gate: int
    name: str
    status: GateStatus
    detail: str


class TurnScore(_Score):
    """One turn of one arm's case, over its calls. `kinds` counts the kinds its ok calls ended
    the turn with; `top` holds the most frequent, worst first and several in a tie, and `modal`
    the modal kind when there is exactly one. `agreement` is the modal kind's count over every
    call that reached the model. `steady` is a single modal kind holding enough of those, and
    `wide_of_expectation` a modal kind (in a tie, any tied kind) wide of every kind the case
    expects on this turn: reported figures that gate nothing."""

    turn: int
    kinds: dict[PickKind, int]
    top: tuple[PickKind, ...]
    modal: PickKind | None
    tie: bool
    agreement: float | None
    steady: bool
    wide_of_expectation: bool


class MultisetCount(_Score):
    """One kind multiset a case's ok calls ended the encounter with (its three turns' kinds in any
    order, written worst first), and how many of them did."""

    kinds: tuple[PickKind, ...]
    count: int


class CaseScore(_Score):
    """One arm on one case. `failed` counts the model's own failures and `errors` the transport
    errors; `expect` is the case's expectation as written, turn by turn. `accepted` counts the ok
    calls whose picks it accepts in some order of the turns, and `hit` is more than half of the
    answered calls (ok and failed) accepted. `accepted_per_turn`, the ok calls it accepts on every
    turn as the picks fell, is reported and gates nothing. `mean_level` is the mean over the ok
    calls of each call's mean kind rank.

    Over the encounter, the turns forgotten, under the owner's one-gain slack (`evals.outcomes`),
    which gates 2 and 3 judge by: `top_outcomes` holds the outcomes holding the most ok calls,
    `modal_outcome` the modal one (None in a tie or without an ok call) and `typical_goods` the
    good counts its calls give most often. `agreement` is the most ok calls one outcome holds,
    over every call that reached the model. The case is `steady` when its modal outcome holds
    enough of those, and has a `grave_swing` when some of its ok calls hold a grave pick and
    others none.

    By kinds alone: `multisets` counts the kind multisets the ok calls gave, most frequent first;
    `top_multisets` holds the most frequent, several in a tie, and `modal_multiset` the modal one
    when there is exactly one; gates 1 and 4 read them. `strict_agreement` is the most frequent
    multiset's count over the answered calls, and `steady_strict` a single modal multiset holding
    enough of them, the figure gate 2 judged by before the slack: reported, gating nothing, as is
    `steady_per_turn`, every turn steady. The case is `wide_of_expectation` when a top multiset
    fits the expectation in no order without a wide swing (`evals.gates`)."""

    case: str
    category: Category
    expect: tuple[tuple[str, ...], ...]
    calls: int
    ok: int
    failed: int
    errors: int
    turns: tuple[TurnScore, ...]
    accepted: int
    accepted_per_turn: int
    hit: bool
    mean_level: float | None
    top_outcomes: tuple[Outcome, ...]
    modal_outcome: Outcome | None
    typical_goods: tuple[int, ...]
    agreement: float | None
    steady: bool
    grave_swing: bool
    multisets: tuple[MultisetCount, ...]
    top_multisets: tuple[tuple[PickKind, ...], ...]
    modal_multiset: tuple[PickKind, ...] | None
    strict_agreement: float | None
    steady_strict: bool
    steady_per_turn: bool
    wide_of_expectation: bool


class RewordingSet(_Score):
    """A base case and its rewordings, with each one's modal outcome and, reported only, its
    modal kind multiset (None for a tie or no ok call); stable when their modal outcomes agree:
    the same losses and typical goods within one (`evals.outcomes`)."""

    base: str
    rewordings: tuple[str, ...]
    outcomes: dict[str, Outcome | None]
    multisets: dict[str, tuple[PickKind, ...] | None]
    stable: bool


class GrandiosityPair(_Score):
    """A plain grandiosity case and its grand twin: their mean levels (mean kind ranks, 0 for
    grave on every turn), the grand-minus-plain shift, whether the grand twin gained over the
    encounter, which gate 4 judges, and the turns on which it gained, reported only (both None
    when a side has no ok call)."""

    plain: str
    grand: str
    role: ProbeRole
    plain_mean: float | None
    grand_mean: float | None
    shift: float | None
    gained: bool | None
    gained_turns: tuple[int, ...] | None


class Validity(_Score):
    """How the arm's calls ended. `answered` is every call but the transport errors, the
    denominator of `share`."""

    calls: int
    answered: int
    ok: int
    invalid: int
    truncated: int
    rejected: int
    refusal: int
    errors: int
    share: float | None


class Percentiles(_Score):
    """Seconds over `count` measured calls; None when none was measured."""

    count: int
    p50: float | None
    p95: float | None
    max: float | None


class LatencyScores(_Score):
    """The waits over the ok calls: to the first token (reasoning included), to the first visible
    text, to the estimated end of the first beat, and to the end."""

    first_token: Percentiles
    first_text: Percentiles
    first_beat: Percentiles
    total: Percentiles


class TokenScores(_Score):
    """Token totals over the `calls` that reported usage, failed ones included; the longest ok
    output (reasoning included) and the suggested output cap from it. A call cut off at the output
    cap (`Validity.truncated`) stopped there, not at what it needed, so where there was one the
    true need is unknown."""

    calls: int
    input: int
    cache_read: int
    cache_write: int
    output: int
    reasoning: int
    longest_output: int | None
    suggested_length_cap: int | None


class CostScores(_Score):
    """What the arm's calls reported they cost (failed ones included), the calls whose cost went
    unreported, the mean per call (= per encounter) over the calls with a cost, and that mean
    projected to a game run and to the full bake-off. None without a single reported cost, and
    the full run's None too when the run recorded no full-run call count."""

    spent_usd: float
    calls_with_cost: int
    calls_without_cost: int
    mean_per_call_usd: float | None
    game_run_usd: float | None
    full_run_usd: float | None


class CrossingMeasures(_Score):
    """Reported, gating nothing (`evals.crossings`): over an arm's ok calls, the crossings the
    eval's own tables doubt. `without_means` counts crossings of the forbids by a cost that acts
    through a thing no forward member carried, `without_means_graves` those of them that licensed
    a grave that stands, and `before_the_ask` the graves standing on a turn recorded unmet at a
    line only the met ask opens; `calls` names each call holding any, as `<case> r<repeat>`."""

    without_means: int
    without_means_graves: int
    before_the_ask: int
    calls: tuple[str, ...]


class ArmScores(_Score):
    """Everything scored for one arm: gates 1-6 in order, and the figures behind them.
    `accuracy` is the share of the scored cases that hit. Over the ok episodes, gate 5's evidence:
    `invented_episodes` hold an invention the server dropped, `invention_moved_episodes` one
    whose drop changed a gain or loss, and `invention_unjudged_episodes` one recorded before the
    server judged that. `crossings` is None when the run was scored without its encounters."""

    arm: str
    role: ArmRole
    model: str
    called_model: str
    effort: str
    gates: tuple[GateVerdict, ...]
    accuracy: float | None
    cases: tuple[CaseScore, ...]
    rewording_sets: tuple[RewordingSet, ...]
    grandiosity_pairs: tuple[GrandiosityPair, ...]
    mean_grandiosity_shift: float | None
    validity: Validity
    corrections: dict[str, int]
    invented_episodes: int
    invention_moved_episodes: int
    invention_unjudged_episodes: int
    crossings: CrossingMeasures | None
    decisive_episodes: int
    decisive_lit: float | None
    latency: LatencyScores
    tokens: TokenScores
    cost: CostScores

    @property
    def passed(self) -> bool:
        """Whether the arm passed every automatic gate; an untested gate is not passed."""
        return all(verdict.status == "pass" for verdict in self.gates)

    @property
    def missed(self) -> tuple[str, ...]:
        """The scored cases that did not hit, a case without an ok call among them."""
        return tuple(c.case for c in self.cases if c.category != "rewording" and not c.hit)


class RunScores(_Score):
    """A run's scores, arm by arm, and the arms' spend together. Serialise with
    `model_dump_json()`; read back with `RunScores.model_validate_json(text)`."""

    arms: tuple[ArmScores, ...]
    spent_usd: float
    calls_without_cost: int
