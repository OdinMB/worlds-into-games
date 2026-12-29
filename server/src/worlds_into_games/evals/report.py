"""The run's `summary.md`, what the owner reads first: the gate table and the decision rule's pick,
the figures behind the gates, and every cost figure he needs to judge spend.

From a scored run (`evals.scoring`), its gate table (`evals.gate_table`), its `meta.json`
(`evals.results`: the prices used, the projection made before the run, the outcome against the
cap) and, when the run had a grader, its records. In order: the recommended arm (the cheapest
passing candidate) or that no arm passes every gate; the gate table, a reference arm marked as no
candidate, and each gate's detail (gate 2's counts the steady cases, for the owner tuning
`STEADY_CASE_SHARE`, names the grave swings, and counts the cases steady by kinds alone and per
turn, figures that gate nothing); the ranking; accuracy per category, then per arm each case's
expectation and modal kinds turn by turn, each turn's agreement and whether every turn was steady
(reported only), its modal kinds over the encounter in any order and whether it was steady by
them alone (reported only), its modal outcome under the owner's one-gain slack, its agreement and
whether it was steady by it (gate 2), its calls accepted in some order of the turns (gate 1) and
on every turn as they fell (reported only), and whether it hit; correction and clamp counts by
kind, with the merges that
repair nothing on a line of their own; latency; output length, the suggested cap
and the calls cut off at the cap; the cost (the prices used, each arm's actual spend beside its
projection, the mean per encounter, per game run and per full run, the grader's spend, the total,
the calls with unreported cost, and where the cap stopped the run); the grader's disagreements, in
kinds; and the cases each failing arm missed.
"""

from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from worlds_into_games.arbiter.resolve import ARBITER_MAX_OUTPUT_TOKENS
from worlds_into_games.evals.cases import CATEGORIES
from worlds_into_games.evals.figures import seconds, usd
from worlds_into_games.evals.gate_table import GateTable
from worlds_into_games.evals.gates import (
    BOOKKEEPING_CORRECTIONS,
    GATED_CORRECTIONS,
    MAX_INVENTED_SHARE,
)
from worlds_into_games.evals.grader_records import GraderRecord, disagreements_in
from worlds_into_games.evals.measured import spend_of
from worlds_into_games.evals.results import RunMeta, RunOutcome
from worlds_into_games.evals.scores import ArmScores, CaseScore, Percentiles, RunScores, TurnScore
from worlds_into_games.evals.scoring import GAME_RUN_ENCOUNTERS, LENGTH_CAP_HEADROOM

__all__ = ["SUMMARY_FILE", "cap_stop_lines", "write_summary"]

SUMMARY_FILE = "summary.md"

_ROLES = {"candidate": "candidate", "reference": "reference, not a candidate"}


def write_summary(
    run_dir: Path,
    scores: RunScores,
    table: GateTable,
    *,
    meta: RunMeta,
    grading: Sequence[GraderRecord] | None = None,
) -> Path:
    """Write `summary.md` into `run_dir` and return its path. `grading` holds the grader's
    records, None for a run without a grader."""
    sections = [
        _heading(run_dir, meta),
        _recommendation(table, scores),
        _gates(table),
        _ranking(table),
        _accuracy(scores),
        _corrections(scores),
        _crossings(scores),
        _latency(scores),
        _length(scores),
        _cost(scores, meta, grading),
        _grader(grading),
        _missed(scores, table),
    ]
    path = run_dir / SUMMARY_FILE
    path.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    return path


def cap_stop_lines(outcome: RunOutcome) -> list[str]:
    """One line for each part of the run the budget cap stopped: the arbiter's calls, the
    grader's; none when the cap stopped nothing."""
    cap = f"Budget cap {usd(outcome.cap_usd, 2)}"
    spent = (
        f"spent {usd(outcome.spent_usd)} (plus {usd(outcome.unknown_usd)} unreported, counted "
        f"at worst case)"
    )
    lines: list[str] = []
    if outcome.stopped_before is not None:
        lines.append(
            f"{cap}: stopped before call {outcome.stopped_before} of {outcome.planned_calls}; "
            f"{spent}"
        )
    if outcome.grader_stopped_before is not None:
        lines.append(
            f"{cap}: grader stopped before grading {outcome.grader_stopped_before} of "
            f"{outcome.grader_planned}; {spent}"
        )
    return lines


# --- formatting -----------------------------------------------------------------------------------


def _cell(text: object) -> str:
    """Text safe inside a table cell."""
    return " ".join(str(text).split()).replace("|", "\\|")


def _table(headers: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    lines = [f"| {' | '.join(headers)} |", f"|{'---|' * len(headers)}"]
    lines += [f"| {' | '.join(_cell(cell) for cell in row)} |" for row in rows]
    return "\n".join(lines)


def _per_turn(values: Iterable[object]) -> str:
    """One value per turn, in turn order."""
    return " / ".join(str(value) for value in values)


def _expected(expect: Sequence[Sequence[str]]) -> str:
    """An expectation's tokens, turn by turn: the kinds and entry ids each turn accepts."""
    return _per_turn(" or ".join(tokens) for tokens in expect)


def _modal(turn: TurnScore) -> str:
    """A turn's modal kind, every tied kind in a tie, or `-` without an ok call."""
    if turn.tie:
        return f"tie: {', '.join(turn.top)}"
    return str(turn.modal) if turn.modal is not None else "-"


def _agreement(score: TurnScore | CaseScore) -> str:
    return f"{score.agreement:.0%}" if score.agreement is not None else "-"


def _kinds_together(kinds: Sequence[str]) -> str:
    """A kind multiset, worst first, joined so it does not read as turn by turn."""
    return " + ".join(kinds)


def _encounter_modal(case: CaseScore) -> str:
    """A case's modal kind multiset, every tied one in a tie, or `-` without an ok call."""
    if case.modal_multiset is not None:
        return _kinds_together(case.modal_multiset)
    if case.top_multisets:
        return "tie: " + " / ".join(map(_kinds_together, case.top_multisets))
    return "-"


def _outcome(case: CaseScore) -> str:
    """A case's modal outcome with its typical goods, every tied one in a tie, or `-` without an
    ok call."""
    if case.modal_outcome is not None:
        typical = " or ".join(map(str, case.typical_goods))
        return f"{case.modal_outcome.label} (typically {typical} good)"
    if case.top_outcomes:
        return "tie: " + " / ".join(outcome.label for outcome in case.top_outcomes)
    return "-"


def _accepted(case: CaseScore) -> str:
    """The calls accepted in some order of the turns, over the answered calls (ok and failed)."""
    return f"{case.accepted}/{case.ok + case.failed}"


def _accepted_per_turn(case: CaseScore) -> str:
    """The calls accepted on every turn as their picks fell, over the answered calls."""
    return f"{case.accepted_per_turn}/{case.ok + case.failed}"


def _yes(flag: bool) -> str:
    return "yes" if flag else "no"


# --- the sections ---------------------------------------------------------------------------------


def _heading(run_dir: Path, meta: RunMeta) -> str:
    arguments = meta.arguments
    lines = [f"# Arbiter bake-off: {run_dir.name}", ""]
    if meta.dry_run:
        lines.append(
            "- **Dry run** on the fake model: every pick, token and cost below is the fake's, "
            "not a model's."
        )
    lines += [
        f"- Prompt version `{meta.prompt_version}`; content `{meta.content_hash[:12]}`; cases "
        f"`{meta.cases_hash[:12]}`.",
        f"- {arguments.get('repeats', 'n/a')} repeat(s) per scored case, "
        f"{arguments.get('reword_repeats', 'n/a')} per rewording; grader: "
        f"{meta.grader_model or 'none'}.",
    ]
    return "\n".join(lines)


def _recommendation(table: GateTable, scores: RunScores) -> str:
    if not table.ranking:
        return "## Recommendation\n\nNo arm passes every gate (1-6)."
    best = table.ranking[0]
    return (
        f"## Recommendation\n\nRecommended arm: **{best.arm}**, the cheapest candidate that passed "
        f"gates 1-6 ({usd(best.mean_cost_per_call_usd, 6)} per encounter, p50 total "
        f"{seconds(best.p50_total_s)}). Gate 7, the prose, waits for the blind ratings "
        f"(blind/pairs.md, then `blind-score`)."
    )


def _gates(table: GateTable) -> str:
    if not table.rows:
        return "## Gate table\n\nNo arm made a call."
    headers = [
        "Arm", "Role", *(f"{cell.gate} {cell.name}" for cell in table.rows[0].cells), "Gates 1-6",
    ]
    rows = [
        [row.arm, _ROLES[row.role], *(cell.status for cell in row.cells),
         "passed" if row.passed else "failed"]
        for row in table.rows
    ]
    details = [
        f"**{row.arm}**\n\n"
        + "\n".join(
            f"- {cell.gate} {cell.name} ({cell.status}): {cell.detail}" for cell in row.cells
        )
        for row in table.rows
    ]
    return "\n\n".join(["## Gate table", _table(headers, rows), "### Gate details", *details])


def _ranking(table: GateTable) -> str:
    head = (
        "## Ranking\n\nThe decision rule: the candidates that passed gates 1-6, cheapest per "
        "encounter first, then fastest p50 total."
    )
    if not table.ranking:
        return f"{head}\n\nNo candidate passed gates 1-6."
    rows = [
        [place, ranked.arm, usd(ranked.mean_cost_per_call_usd, 6), seconds(ranked.p50_total_s)]
        for place, ranked in enumerate(table.ranking, start=1)
    ]
    return f"{head}\n\n" + _table(["#", "Arm", "Mean cost per encounter", "p50 total"], rows)


def _accuracy(scores: RunScores) -> str:
    present = {case.category for arm in scores.arms for case in arm.cases}
    categories = [category for category in CATEGORIES if category in present]

    def share(arm: ArmScores, category: str) -> str:
        cases = [case for case in arm.cases if case.category == category]
        hits = sum(case.hit for case in cases)
        return f"{hits}/{len(cases)} ({hits / len(cases):.0%})" if cases else "-"

    rows = [[arm.arm, *(share(arm, category) for category in categories)] for arm in scores.arms]
    head = (
        "## Accuracy by category\n\nCases that hit: more than half of their answered calls end "
        "with picks the expectation accepts, the turns taken in some order. A rewording keeps "
        "its base's expectation.\n\n" + _table(["Arm", *categories], rows)
    )
    return "\n\n".join([head, *(_cases(arm) for arm in scores.arms)])


def _cases(arm: ArmScores) -> str:
    """One arm's cases: what each expects turn by turn, its modal kinds and their agreement (the
    modal kind's share of the answered calls) turn by turn, whether every turn was steady and its
    calls accepted on every turn as they fell, which gate nothing; its modal kinds over the
    encounter in any order and whether it was steady by them alone, which gate nothing; its modal
    outcome under the owner's one-gain slack, its agreement and whether it was steady by it, which
    gate 2 judges; its calls accepted in some order of the turns over those answered, and whether
    it hit, which gate 1 judges."""
    headers = [
        "Case", "Category", "Expected (turn 1 / 2 / 3)", "Modal kinds per turn",
        "Agreement per turn", "Steady per turn (reported, not gating)",
        "Accepted per turn (reported, not gating)", "Modal kinds over the encounter",
        "Steady by kinds alone (reported, not gating)", "Modal outcome", "Agreement", "Steady",
        "Accepted", "Hit",
    ]
    rows = [
        [case.case, case.category, _expected(case.expect), _per_turn(map(_modal, case.turns)),
         _per_turn(map(_agreement, case.turns)), _yes(case.steady_per_turn),
         _accepted_per_turn(case), _encounter_modal(case), _yes(case.steady_strict),
         _outcome(case), _agreement(case), _yes(case.steady), _accepted(case), _yes(case.hit)]
        for case in arm.cases
    ]
    return (
        f"### Cases, {arm.arm}\n\nSteady (gate 2): one outcome over the encounter in enough of "
        "the answered calls, where calls with the same losses and gains one apart end the same "
        "way. Accepted (gate 1): the picks fit the turns' expectations in some order. The "
        "per-turn figures and steadiness by kinds alone are reported only.\n\n"
        + _table(headers, rows)
    )


def _corrections(scores: RunScores) -> str:
    kinds = sorted(
        {kind for arm in scores.arms for kind in arm.corrections} - set(BOOKKEEPING_CORRECTIONS)
    )
    head = (
        "## Corrections and clamps\n\nEvery change the server made to an ok episode, by kind. "
        f"{' and '.join(GATED_CORRECTIONS)} count toward gate 5, which tolerates them in at most "
        f"{float(MAX_INVENTED_SHARE):.0%} of the ok episodes and in none where the drop changed a "
        "gain or loss; the rest are counted, not gated."
    )
    sections = [head]
    if kinds:
        rows = [
            [arm.arm, *(arm.corrections.get(kind, 0) for kind in kinds)] for arm in scores.arms
        ]
        sections.append(_table(["Arm", *kinds], rows))
    else:
        sections.append("No corrections.")
    merged = [
        f"{arm.arm} {kind} {arm.corrections[kind]}"
        for arm in scores.arms
        for kind in BOOKKEEPING_CORRECTIONS
        if arm.corrections.get(kind)
    ]
    if merged:
        sections.append(
            "Bookkeeping, not counted above: a member's own trait named beside the member, merged "
            f"into the member's entry: {'; '.join(merged)}."
        )
    return "\n\n".join(sections)


def _crossings(scores: RunScores) -> str:
    head = (
        "## Crossings the evals' tables doubt\n\nReported, gating nothing. The game takes each "
        "crossing as the arbiter claims it; the bake-off's own tables (`evals/crossings.py`) "
        "count those the scene could not hold: a cost crossing without the thing it acts "
        "through carried forward, those of them that licensed a grave that stands, and a grave "
        "standing on an unmet turn at a line only the met ask opens."
    )
    rows = [
        [arm.arm, arm.crossings.without_means, arm.crossings.without_means_graves,
         arm.crossings.before_the_ask, ", ".join(arm.crossings.calls) or "none"]
        for arm in scores.arms
        if arm.crossings is not None
    ]
    if not rows:
        return f"{head}\n\nNot measured: the run was scored without its encounters."
    headers = [
        "Arm", "Crossings without the thing", "Of them licensing a grave",
        "Graves before the ask opened the line", "Calls",
    ]
    return f"{head}\n\n" + _table(headers, rows)


def _latency(scores: RunScores) -> str:
    def spread(p: Percentiles, *, top: bool = False) -> str:
        shown = [seconds(p.p50), seconds(p.p95), *([seconds(p.max)] if top else [])]
        return " / ".join(shown)

    rows = [
        [arm.arm, spread(arm.latency.first_token), spread(arm.latency.first_text),
         spread(arm.latency.first_beat), spread(arm.latency.total, top=True),
         arm.latency.total.count]
        for arm in scores.arms
    ]
    headers = [
        "Arm", "First token p50 / p95", "First text p50 / p95", "First beat p50 / p95",
        "Total p50 / p95 / max", "Ok calls timed",
    ]
    return (
        "## Latency\n\nOver the ok calls. The first token may be reasoning; the first text is "
        "the first visible output (the hidden judgement), so the wait between the two is "
        "reasoning.\n\n" + _table(headers, rows)
    )


def _length(scores: RunScores) -> str:
    rows = [
        [arm.arm, arm.tokens.longest_output or "n/a", arm.tokens.suggested_length_cap or "n/a",
         arm.validity.truncated]
        for arm in scores.arms
    ]
    headers = ["Arm", "Longest ok output", "Suggested length cap", "Calls cut off at the cap"]
    return (
        f"## Output length\n\nTokens, reasoning included. The suggested cap is the longest ok "
        f"output x {LENGTH_CAP_HEADROOM}; the arbiter's cap is now {ARBITER_MAX_OUTPUT_TOKENS}. "
        "A call cut off at the cap never showed what it needed, so where any was, the true need "
        "is unknown.\n\n" + _table(headers, rows)
    )


def _cost(scores: RunScores, meta: RunMeta, grading: Sequence[GraderRecord] | None) -> str:
    prices = [
        [model, *(_price(price, key) for key in ("input", "cache_read", "cache_write", "output"))]
        if price
        else [model, "no verified price", "", "", ""]
        for model, price in meta.prices.items()
    ]
    projected = {line.name: line.total_usd for line in meta.projection.arms}
    rows: list[list[object]] = [
        [
            arm.arm,
            arm.validity.calls,
            usd(arm.cost.spent_usd),
            arm.cost.calls_without_cost,
            usd(arm.cost.mean_per_call_usd, 6),
            usd(arm.cost.game_run_usd),
            usd(arm.cost.full_run_usd),
            usd(projected.get(arm.arm)),
        ]
        for arm in scores.arms
    ]
    grader_spent, grader_unknown = spend_of(grading or [])
    if grading is not None:
        grader_projected = meta.projection.grader.total_usd if meta.projection.grader else None
        rows.append(
            ["grader", len(grading), usd(grader_spent), grader_unknown, "", "", "",
             usd(grader_projected)]
        )
    calls = sum(arm.validity.calls for arm in scores.arms) + len(grading or [])
    rows.append(
        ["total", calls, usd(scores.spent_usd + grader_spent),
         scores.calls_without_cost + grader_unknown, "", "", "",
         usd(meta.projection.total_usd)]
    )
    full_run = meta.full_run_calls_per_arm
    headers = [
        "Arm", "Calls", "Spent", "Calls with unreported cost", "Mean per encounter",
        f"Per {GAME_RUN_ENCOUNTERS}-encounter game run",
        f"Full run ({full_run if full_run is not None else 'n/a'} calls)",
        "Projected before the run",
    ]
    return "\n\n".join(
        [
            "## Cost",
            "### Prices used (USD per 1M tokens)",
            _table(["Model", "Input", "Cache read", "Cache write", "Output"], prices),
            "### Spend",
            "Spent is what the calls reported. A call whose cost went unreported is unknown, "
            "never free. One call is one encounter; the game run and full run multiply its mean. "
            "The projection is the estimate shown before the run.",
            _table(headers, rows),
            _cap(meta.outcome),
        ]
    )


def _price(price: Mapping[str, float], key: str) -> str:
    return f"{price[key]:g}" if key in price else "n/a"


def _cap(outcome: RunOutcome | None) -> str:
    if outcome is None:
        return "The run's outcome against its budget cap was not recorded: it did not finish."
    stops = cap_stop_lines(outcome)
    if stops:
        return "\n\n".join(stops)
    return (
        f"Budget cap {usd(outcome.cap_usd, 2)}: not reached; spent {usd(outcome.spent_usd)} "
        f"(plus {usd(outcome.unknown_usd)} unreported, counted at worst case)."
    )


def _grader(grading: Sequence[GraderRecord] | None) -> str:
    if grading is None:
        return "## Grader\n\nNo grader in this run (`run --grader` adds one)."
    verdicts = sum(record.status == "ok" for record in grading)
    head = (
        f"## Grader\n\n{len(grading)} episode(s) sent to the grader: {verdicts} verdict(s), "
        f"{len(grading) - verdicts} without one."
    )
    disagreements = disagreements_in(grading)
    if not disagreements:
        return f"{head}\n\nNo disagreement with an expectation or the arbiter."
    rows = [
        [d.record.arm, d.record.case, d.record.repeat, _per_turn(d.record.arbiter_kinds),
         _per_turn(d.record.grader_kinds or ()), _expected(d.record.expect),
         _yes(bool(d.record.fair)), ", ".join(d.reasons), d.record.why or ""]
        for d in disagreements
    ]
    headers = [
        "Arm", "Case", "Repeat", "Arbiter's kinds", "Grader's kinds", "Expected", "Fair",
        "Listed for", "Why",
    ]
    return f"{head}\n\n### Disagreements\n\n" + _table(headers, rows)


def _missed(scores: RunScores, table: GateTable) -> str:
    failing = {row.arm for row in table.rows if not row.passed}
    lines = [
        "## Cases missed",
        "",
        "The scored cases each arm that failed gates 1-6 missed: no more than half of their "
        "answered calls ended with picks the expectation accepts in some order of the turns, or "
        "no call was ok.",
    ]
    for arm in scores.arms:
        if arm.arm not in failing:
            continue
        by_id = {case.case: case for case in arm.cases}
        missed = [f"  - {_miss(by_id[case_id])}" for case_id in arm.missed]
        lines += ["", f"- **{arm.arm}**:{'' if missed else ' none'}", *missed]
    if not failing:
        lines += ["", "Every arm passed gates 1-6."]
    return "\n".join(lines)


def _miss(case: CaseScore) -> str:
    given = (
        f"modal {_encounter_modal(case)} over the encounter "
        f"({_per_turn(map(_modal, case.turns))} turn by turn)"
        if case.ok
        else "no ok call"
    )
    return (
        f"{case.case}: {given}; {_accepted(case)} accepted in some order; expected "
        f"{_expected(case.expect)}"
    )
