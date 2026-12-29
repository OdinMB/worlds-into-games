---
id: ADR-0007
title: Gates 1 and 4 judge a call's picks over the encounter, in any order of the turns
status: accepted
date: 2026-11-24
deciders: ["claude-code (AI)"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0007 · Gates 1 and 4 judge a call's picks over the encounter, in any order of the turns

## Context

ADR-0006 moved gate 2 (consistency) and gate 3 (rewording) to an encounter's kinds in any order,
following the owner's "Steady enough" (`concept/decisions.md`, 2026-11-24): repeats count as the
same when they end with "the same kinds of consequence, in any order". The player sees only what
the crew gained and lost, never on which page it fell. Gate 1 (accuracy) and gate 4 (grandiosity)
stayed per turn: a call was accepted only when each turn's pick was one that turn's expectation
accepts, and a weak plan's grand twin failed gate 4 when its modal kind ranked higher on any
single turn.

The paid run `server/eval-results/2026-11-24_1533_luna-low/` (graded in `grading.md`) showed
what that costs:

- `stranger-at-the-fire-quiet-host-plain` missed gate 1 on timing alone. Four of its five calls
  gave the expected gains, one good word and one gift, but put the courtesy's entry on turn 1,
  where the expectation said none. The prompt's own timing rule puts it there.
- Gate 4 failed on `seven-ropes-spade-and-haggling-grand` alone: its twins held the same kinds in
  four of five calls each, with a mean shift of +0.00, and the grand twin "gained" on turn 2 only
  because a bad entry fell on turn 1 in one twin and on turn 2 in the other.

The coordinator of round 3 settled the change and asked for it to be recorded here. The owner's
decision it follows from is his; the gate rule below is the agent's reading of it.

## Decision

- **Gate 1 accepts a call by its picks over the encounter.** A call is accepted when its three
  picks can be given to the three turns, in some order, so that each turn's expectation accepts
  the pick it is given (`evals.gates.accepted_in_some_order`). A case hits when more than half of
  its answered calls are accepted, as before.
- **Gate 1's anchor check reads the modal multiset.** An anchor fails the gate when its modal
  kind multiset, or any tied one, has no order in which every kind sits on a turn that expects a
  kind it is not wide of (grave against good).
- **Gate 4 compares the twins' modal multisets.** A weak plan's grand twin fails the gate when one
  of its tied modal multisets, worst first, ranks above one of the plain case's at some place. The
  mean shift was already order-free and is unchanged.
- **The per-turn figures stay, reported only.** `CaseScore.accepted_per_turn`, each turn's
  `wide_of_expectation` and `GrandiosityPair.gained_turns` are kept in `scores.json`, the summary's
  case table and the gate details, labelled as gating nothing.
- Expectations are still written per turn. A case that wants a pick on a particular turn can no
  longer say so; one that wants a set of gains and losses writes one token per turn and lets the
  gate find the order.

This narrows ADR-0006 to all four judging gates and does not supersede it: its met-or-unmet ask,
its gates 2 and 3 and its id repairs hold as written.

## Consequences

- Gates 1 to 4 now all measure what the player sees: the gains and losses an encounter ends with,
  and above all whether someone is hurt or taken.
- `quiet-host-plain` hits with the run's own calls, and the spade pair no longer fails gate 4.
- **Worse:** no gate holds the timing of a pick. A judge that puts a gain on a turn its story
  contradicts, or the ask's own entry before the ask is met, passes gates 1 to 4. The per-turn
  figures still show it, and the server's ask check (ADR-0008) catches a pick against the turn's
  recorded ask.
- **Worse:** run folders scored before this entry compare their accuracy and grandiosity with
  later runs on different rules. Rescoring one with `evals score` applies the new ones.
- **Revisit** if the per-turn figures show picks landing on turns that contradict the story, or
  if the owner wants a timing rule back for some case.

## Alternatives considered

- **Editing the timing out of each expectation** (accepting the ask's entry on turn 1 for
  quiet-host). It fixes one case and leaves the rule that caused the miss; the next case with a
  movable pick would miss the same way.
- **Writing expectations as multisets.** It states the intent directly, but rewrites every case's
  format and loses the per-turn figures the owner reads. The permutation match gives the same
  verdict on the per-turn form.
- **Comparing mean ranks only for gate 4.** The mean shift already does that; the weak-plan check
  is there to catch a single gain the mean averages away, so it compares the multisets place by
  place.
