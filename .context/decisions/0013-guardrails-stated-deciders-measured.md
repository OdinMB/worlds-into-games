---
id: ADR-0013
title: The server keeps only guardrails, each stated to the arbiter; what a cost needs and when a line opens move to the evals
status: accepted
date: 2026-11-24
deciders: ["claude-code (AI)"]
context-repo: worlds-into-games
supersedes: ["ADR-0008", "ADR-0010"]
themes: [ai-risk]
---

# ADR-0013 · The server keeps only guardrails, each stated to the arbiter; what a cost needs and when a line opens move to the evals

## Context

Rounds 3 and 4 of the arbiter's fixes gave the server two checks that read authored tables to
decide whether a crossing of the forbids happened:

- **What a cost needs** (ADR-0008). A trait or scar could list the items its cost acts through
  (`Trait.cost_needs`; Iron-Faith listed the hem needle, the iron spade and, from round 4, a new
  salt-cutter's knife, which Short Temper listed alone). When no forward member carried one,
  `arbiter.cost_means` cleared the claimed crossing as an `invented_reference`, and the grave it
  licensed was dropped.
- **When a line opens** (ADR-0010). A grave entry could carry `ask: met-this-turn`
  (`seven-ropes-rope-snatched` did): the consequence clamp dropped it on any turn whose recorded
  ask was unmet, and `enforce` cleared any crossing of that line on such a turn.

The paid run `server/eval-results/2026-11-24_1834_luna-low/` (graded in `grading.md`, section 1)
had a third invented crossing, of a kind neither check sees: Nour's Counts Aloud, a speaking cost,
stepping off the line of stakes. The grading proposed a third table, the costs that can cross each
forbids line.

The owner then decided "A narrative rogue, not a rules engine" (`concept/decisions.md`,
2026-11-24): the game holds no hard-coded tables of weaknesses, what they need or what they can
cross; tables and deterministic checks are fine in the evals, to measure the arbiter; code
guardrails stay for consequences that must never happen, each also stated in the arbiter's
instructions; a guardrail bounds outcomes and never decides a specific encounter's outcome. The
same day he struck "A touched weakness always fires": a weakness the situation touches is likely
to show, and whether it fires is the arbiter's judgement in the story. The coordinator of round 5
settled which checks are guardrails and which decide outcomes, and asked for the deciders to be
moved into the evals; the shapes below are the agent's.

## Decision

**The sort.** Every server check in `arbiter/` and `content/` is one of two kinds.

- **Guardrails, which stay**, because they bound what any outcome may be:
  - at most one pick per turn (the schema), each entry once, from the encounter's own list, on a
    target the entry may fall on (`Encounter.targets_for`, and the once-per-encounter rules: a
    rest on a member who arrived Spent and has not rested, a wound card not held nor taken
    earlier, an item carried and neither spent on the ask nor lost, nothing on a member already
    out);
  - a grave pick only on a turn whose fired costs hold a crossing of its target's that the
    arbiter itself claims;
  - the wound caps, a grave wound outside them, and the server alone deciding who is Lost;
  - a pick against the arbiter's own recorded ask: the `ask: met` and `ask: unmet-at-end` tags
    are authored facts about the entry, and the check holds the arbiter to its own account, with
    the exception for an entry moved back from a picked last turn (ADR-0008, carried on below);
  - a Spent after a kept rest dropped (`stale_spent`);
  - ids and pictures that exist, actors in the scene, fired costs that are their member's own,
    items someone forward carries (a member whose cost fired may take another forward member's,
    ADR-0011), the shape limits, and the content's load checks.
- **Outcome-deciders, which leave the game**: `Trait.cost_needs` with `arbiter.cost_means`, and
  `ask: met-this-turn` with its clamp branch and its crossing check. A fired cost's crossing is
  now the arbiter's own claim, which the grave rule reads as it is. The salt-cutter's knife leaves
  the content too, since nothing but `cost_needs` needed it. The well's grave keeps its `when`,
  which states in prose that nobody can drink before the water rises.

**Measured in the evals instead.** `evals/crossings.py` holds the eval's own tables:
`COST_NEEDS` (Iron-Faith acts through the hem needle or the iron spade; Short Temper through a
knife no item is) and `CROSSED_ONCE_THE_ASK_IS_MET` (`seven-ropes-forbids-people-first`). Over an
arm's ok episodes, as the server kept them, scoring counts the crossings claimed without the thing
the table says the cost needs, those of them that licensed a grave that stands, and the graves
standing at such a line on a turn recorded unmet, and names the calls. The figures are reported in
`scores.json` (`ArmScores.crossings`) and the summary, and gate nothing. Scoring reads them only
when given the run's encounters, as a run and `evals score` do. The fake arbiter reads the same
tables, so a dry run holds nothing they doubt.

**What still holds of ADR-0008**, unchanged: the `met` and `unmet-at-end` tags and their clamp,
with the moved-back exception; the repair of a pick that shortens exactly one entry; a member's
trait named beside the member merged as `liability_merged` bookkeeping; and the fake arbiter
following the server's rules. Nothing of ADR-0010 holds.

**Every guardrail is stated once in the arbiter's instructions** (`arbiter/prompt.py`). Added in
this round: each consequence line marks the ask it needs ("Needs the ask met.", "The price of the
ask still unmet at the end.") and a judging rule says where such a pick stands; the grave rule
names the arbiter's own claim in the same turn; a rest ends Spent at once; the falls-on lines name
a card taken earlier, an item lost already and a rest already given; no consequence falls on a
member already out; a beat's item may be one a cost of the actor's takes from another forward
member; a grave wound counts toward neither cap.

**Firing follows the owner's reading.** The prompt says a cost the scene plainly touches is likely
to show, that whether it fires is the arbiter's judgement and the story says so, and that a fired
cost is listed and shown; the wording that made Spent and touched costs fire every turn is gone.
The fake arbiter fires a cost a turn touches (a bad pick's acting member's, and Spent for a member
who acts) three times in four by seed, and a grave's crossing cost always. The eval cases keep
their expectations: the ones whose why said a cost fires every time already accepted a judge who
holds it back, and their whys now say so.

## Consequences

- The game no longer decides any crossing from a table: the arbiter judges it from the facts and
  the authored prose, and the server only bounds what follows from its claim.
- The bake-off still sees the two kinds of invented crossing behind the 15:33 and 17:01 grave
  swings, now as reported figures. On the 18:34 run's own episodes they read zero, and rescored
  under today's server its picks are unchanged.
- **Worse:** an invented crossing through a thing nobody carried, or a drink before the well's
  water rose, now takes a member in play; only the prompt's rules and the eval's count stand
  against it, and gate 5 no longer counts such a crossing, which these checks used to file as an
  `invented_reference`.
- **Worse:** with firing the arbiter's call, repeats of the three anchors that expect a grave
  (`seven-ropes-iron-down-the-shaft`, `noon-city-sun-struck-drinks`,
  `empty-waystation-lamp-rumour-gate-barred`) may split on it, and gate 2 fails on any grave swing.
- **Worse:** the eval's tables are kept by hand: a new iron item, or a new cost that acts through a
  thing, is invisible to the measure until added. They cover two kinds of invention only; the
  18:34 run's invented step is a third.
- **Worse:** the prompt is longer, by the rules and the marks above.
- **Revisit** if the measures show such crossings recurring in paid runs, if the anchors' graves
  swing, or if the owner names a consequence that must never happen and is not bounded yet.

## Alternatives considered

- **The grading's `crossed_by` table per forbids variant**, shown to the arbiter and used as a
  server backstop. It is a table of what weaknesses can cross, which the owner's decision rules out
  of the game.
- **Keeping `cost_needs` in the content and reading it only from the evals.** The content would
  still carry a table the game does not use; the eval's table under `evals/` says plainly whose it
  is.
- **Keeping the knife as an ordinary item.** No case, no art and no other content used it; it was
  added only to give Short Temper something to need.
- **Dropping the checks without a measure.** It would lose sight of the inventions that caused the
  last runs' grave swings.
