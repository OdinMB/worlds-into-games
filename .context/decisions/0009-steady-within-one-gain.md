---
id: ADR-0009
title: Gates 2 and 3 count calls as one outcome when their losses match and their gains differ by at most one
status: accepted
date: 2026-11-24
deciders: ["claude-code (AI)"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0009 · Gates 2 and 3 count calls as one outcome when their losses match and their gains differ by at most one

## Context

ADR-0006 judged gate 2 (consistency) by a case's modal kind multiset: a case was steady when one
set of kinds over the encounter, in any order, held 4 in 5 of its answered calls. Gate 3
(rewording) compared the members' modal multisets, and the grader's modal episode was a call with
that multiset. ADR-0007 moved gates 1 and 4 to the same multisets and left gates 2 and 3 as they
were.

The paid run `server/eval-results/2026-11-24_1701_luna-low/` (graded in `grading.md`) failed gate 2
at 21 of 31 steady cases, with 25 needed, and one grave swing. Of its 10 unsteady cases, 6 differed
only in how many goods their repeats earned, with no bad pick in any call, and 10 of the 21 steady
cases held at exactly 4 in 5.

The owner then added to "Steady enough" (`concept/decisions.md`, 2026-11-24): repeats whose losses
and grave harms match still count as steady when their gains differ by at most one. The slack is
the owner's decision. This entry records how the gates carry it out, which is the agent's reading;
the coordinator of round 4 asked for it.

## Decision

- **Two calls end the same way** when their losses, the bad and grave kinds over the encounter as
  a multiset, match, and their good counts differ by at most one. The gates read kinds, not entry
  ids, as before.
- **A case's outcome is a group of calls.** "Within one" is not transitive (no good, one good and
  two goods), so an outcome is one loss multiset with a span of one in goods, written with the
  good counts its calls give (`evals/outcomes.py`). The modal outcome is the one holding the most
  ok calls. Two outcomes holding as many that share calls (the same losses and a good count in
  common) do not split the case: the one with fewer goods is taken, worst first as in every tie
  here. Two that share no call tie, and leave no modal outcome. A case's agreement is the calls its
  modal outcome holds over its answered calls; its typical goods are the good counts its modal
  outcome's calls give most often.
- **Gate 2:** a case is steady when its modal outcome holds at least `CASE_AGREEMENT` (4 in 5) of
  its answered calls. `STEADY_CASE_SHARE` stays at 80%. A grave pick in some ok calls and not in
  others still fails the gate outright, whatever the share.
- **Gate 3:** a rewording set is stable when every member has a modal outcome, all with the same
  losses, and their typical goods lie within one of each other.
- **The modal episode** the grader and the blind export read is an ok call that ends with the
  modal outcome's losses and one of its typical good counts.
- **Reported, gating nothing:** steadiness by kinds alone, the rule before the slack, beside the
  per-turn figure, in `scores.json`, the summary's case table and gate 2's detail. Gates 1 and 4
  keep reading the modal kind multisets.

This narrows ADR-0006 (gates 2 and 3 and the modal episode) and ADR-0007 (which kept them), and
supersedes neither: their met-or-unmet ask, their id repairs and their gates 1 and 4 hold as
written.

## Consequences

- Rescored under these rules, the 17:01 run's own calls hold 29 of 31 cases steady (21 by kinds
  alone). Gate 2 still fails there, on `seven-ropes-spade-and-haggling-grand`'s grave swing alone;
  ADR-0010 closes the route that swing took. Gate 3 is unchanged on that run, at 7 of 8.
- A good-count split of one no longer fails a case, which is the variance the owner accepted.
- **Worse:** most of the 17:01 run's good-count splits were real faults with content fixes (a good
  lost to the turns' order, a `when` read as a menu). The gate no longer sees them; the strict
  figure and the grading still do.
- **Worse:** an outcome's span can take in one stray call on one side, so a case's agreement can
  read higher than its typical outcome's share. Gate 3 compares typical goods rather than spans to
  keep a stray from splitting a set.
- **Worse:** resolving a tie of outcomes that share calls to the one with fewer goods is a fixed
  but arbitrary choice; it matters only for which outcome is reported and which calls the grader
  may read.
- **Revisit** if the owner retunes the slack or the 80% bar, or if cases steady only under the
  slack turn out to hide faults the player notices.

## Alternatives considered

- **The modal loss multiset first, then the best span of goods inside it.** It can miss the
  largest group of agreeing calls when two loss multisets hold similar counts; taking the
  outcome that holds the most calls states the same rule more simply.
- **Goods within one of the modal good count.** That is a span of two: calls with no good and
  two goods would count as one outcome, which the owner's rule does not allow.
- **Every tie between outcomes leaves no modal outcome.** A case with no good, one good three
  times and two goods would be unsteady although either four of its five calls agree.
- **Comparing rewording members by their outcomes' spans.** Two members with the same typical
  goods but strays on opposite sides would fail, making gate 3 stricter than before the slack.
- **Leaving gate 3 on kinds alone.** It judges the same notion of a case's typical outcome as gate
  2 (ADR-0006), so a slack in one and not the other would let them contradict.
