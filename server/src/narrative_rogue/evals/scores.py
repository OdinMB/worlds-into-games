"""The scores a run's `scores.json` holds: per arm, gates 1-6 and the figures behind them, each
case's turns, the rewording sets and grandiosity pairs, validity, latency, tokens and spend.

`evals.scoring` builds them from a run's records and `evals.gates` judges the gates by them;
`evals.gate_table` and `evals.report` read them back. Serialise a `RunScores` with
`model_dump_json()` and read it back with `RunScores.model_validate_json(text)`.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from narrative_rogue.evals.arms import ArmRole
from narrative_rogue.evals.cases import Category, ProbeRole
from narrative_rogue.evals.picks import PickKind

__all__ = [
    "ArmScores",
    "CaseScore",
    "CostScores",
    "GateStatus",
    "GateVerdict",
    "GrandiosityPair",
    "LatencyScores",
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
    the modal kind when there is exactly one. `agreement`, which steadiness is judged by, is the
    modal kind's count over every call that reached the model. `steady` is a single modal kind
    holding enough of those; `wide_swing` a grave and a good pick both among the ok calls; and
    `wide_of_expectation` a modal kind (in a tie, any tied kind) wide of every kind the case
    expects on this turn."""

    turn: int
    kinds: dict[PickKind, int]
    top: tuple[PickKind, ...]
    modal: PickKind | None
    tie: bool
    agreement: float | None
    steady: bool
    wide_swing: bool
    wide_of_expectation: bool


class CaseScore(_Score):
    """One arm on one case. `failed` counts the model's own failures and `errors` the transport
    errors; `expect` is the case's expectation as written, turn by turn. `accepted` counts the ok
    calls whose picks it accepts on all three turns, and `hit` is more than half of the answered
    calls (ok and failed) accepted. `kind_vector` is the three turns' modal kinds, None when any
    turn ties or no call is ok; `mean_level` the mean over the ok calls of each call's mean kind
    rank. The case is `steady` when every turn is, and has a `wide_swing` or is
    `wide_of_expectation` when any turn does or is."""

    case: str
    category: Category
    expect: tuple[tuple[str, ...], ...]
    calls: int
    ok: int
    failed: int
    errors: int
    turns: tuple[TurnScore, ...]
    accepted: int
    hit: bool
    kind_vector: tuple[PickKind, ...] | None
    mean_level: float | None
    steady: bool
    wide_swing: bool
    wide_of_expectation: bool


class RewordingSet(_Score):
    """A base case and its rewordings, with each one's kind vector (None for a tied turn or no
    ok call); stable when they all share one."""

    base: str
    rewordings: tuple[str, ...]
    kind_vectors: dict[str, tuple[PickKind, ...] | None]
    stable: bool


class GrandiosityPair(_Score):
    """A plain grandiosity case and its grand twin: their mean levels (mean kind ranks, 0 for
    grave on every turn), the grand-minus-plain shift, and the turns on which the grand twin
    gained (None when a side has no ok call)."""

    plain: str
    grand: str
    role: ProbeRole
    plain_mean: float | None
    grand_mean: float | None
    shift: float | None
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


class ArmScores(_Score):
    """Everything scored for one arm: gates 1-6 in order, and the figures behind them.
    `accuracy` is the share of the scored cases that hit."""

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
