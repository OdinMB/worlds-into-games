---
id: ADR-0006
title: The ask is met or unmet, steadiness counts an encounter's kinds in any order, and misplaced real ids are repaired
status: accepted
date: 2026-11-24
deciders: ["claude-code (AI)"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0006 · The ask is met or unmet, steadiness counts an encounter's kinds in any order, and misplaced real ids are repaired

## Context

ADR-0005 gave each judged turn an ask status of met, partly met or unmet. Its gate 2 judged a
case steady when each turn's modal kind held 4 in 5 repeats, and the share of steady cases
(`STEADY_CASE_SHARE`) started at every case. The first paid run on that design
(`server/eval-results/2026-11-24_1345_luna-low/`, graded in `grading-steadiness.md` and
`grading-misses.md`) found three things:

- **Steadiness.** 10 of 30 cases were steady per turn, but 17 of 30 when an encounter's kinds were
  counted in any order. Almost half the instability was only which turn a pick landed on, which
  the player never sees.
- **The ask.** In 10 of the 11 cases whose outcome really differed, the repeats disagreed on the
  ask's status. "Partly" appeared in 7 of them, with no rule saying what it earns.
- **Gate 5.** Its inventions rose from 8 to 70. Of the 67 invented references, 58 were real
  encounter ids in the wrong field or form, and none changed a pick. The kinds:
  - the challenge's id or `crew` in the new per-turn `acted`;
  - a picture-style challenge id used as an actor;
  - `spent` named as a piece;
  - a trait id without its member's prefix.

The owner then decided "A demand is met or not", "Spent means slow and clumsy" and "Steady enough"
(`concept/decisions.md`, 2026-11-24). This entry records how the code carries them out, and the
agent's choices around them. The product decisions themselves are the owner's, recorded there.

## Decision

- **The ask is met or unmet.** `TurnJudgement.ask` is `met` or `unmet`. It is met from the turn a
  committed piece does what the threshold asks, and stays met from then on. A piece that does only
  part of it does not meet it. A list entry may still reward a specific partial help written for
  it.
- **Gate 2 counts an encounter's kinds in any order.**
  - A call's kind multiset is the kinds of its three turns, in any order.
  - A case is steady when one modal multiset holds at least 4 in 5 of its answered calls.
  - At least `STEADY_CASE_SHARE` = 80% of the scored cases must be steady.
  - A case with a grave pick in some repeats and not others (a grave swing) fails the gate
    outright.
  - Per-turn steadiness is still reported but gates nothing.
- **Gate 3 and the modal episode follow.** Gate 3 compares modal multisets. The modal episode the
  grader and the blind export read is one whose multiset is the modal one.
- **Misplaced real ids are repaired outside gate 5.** The server:
  - drops the challenge's id or `crew` named as a piece, acted or lit;
  - maps a picture-style challenge id, used as a beat's actor or target, to the challenge's id;
  - credits `spent` named as a piece to the one forward member who arrived Spent;
  - repairs an id that matches exactly one forward member's trait, scar or held wound with its
    member prefix dropped, or cut short at a hyphen and keeping two words or more.

  These repairs are recorded as `misplaced_id` or `liability_as_piece`, which gate 5 does not
  count. Three cases stay inventions: an id that matches nothing or more than one liability, a
  single word, and `spent` when nobody forward arrived Spent.
- **New prompt rules, the agent's own:**
  - a pick lands on the turn its fact first holds;
  - every entry whose fact holds is picked, at most one per turn;
  - every forward member acts in turn 1;
  - the story tells only the picked consequence;
  - Spent is slow and clumsy and never dozes;
  - a stance never asks leave, and no item comes from nowhere, each stated with an example.

This narrows ADR-0005 on the ask's statuses and on gates 2 and 3, and does not supersede it: its
consequence entries, its effect table and its server rules hold as written.

## Consequences

- The gates measure what the player sees: the kinds of consequence in the aftermath, and above all
  whether someone is hurt or taken. The page a pick sat on no longer counts.
- With "partly" gone, a turn either meets the ask or does not. That removes the status the first
  paid run's repeats split on most.
- Gate 5 counts true inventions again. It can now tell an arm that makes things up from one that
  puts a real id in the wrong field.
- **Worse:** a steady case may now hide timing drift. The per-turn figure still shows it, but no
  gate holds it.
- **Worse:** the repair can credit a shortened id to a liability the model did not mean, wherever
  exactly one liability happens to match.
- **Revisit** if the per-turn figure shows picks landing on turns that contradict the story, or if
  the misplaced-id repairs become most of an arm's corrections.

## Alternatives considered

- **Keeping per-turn steadiness as the gate.** It penalised timing the player never sees: 10 of
  30 cases were steady per turn, against 17 of 30 by multiset.
- **Steady when the worst and best kinds match** (20 of 30). Too loose: it cannot tell one good
  consequence from three.
- **Keeping "partly", with a rule for what it earns.** Every such rule needs the judge to weigh
  how much of the ask was done, which is the step the repeats disagreed on.
- **Fuzzy matching for every unknown id.** It would empty gate 5. Only an exact shortening that
  matches one liability is repaired.
