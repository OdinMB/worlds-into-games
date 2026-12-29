---
id: ADR-0005
title: Each turn ends with one authored consequence the arbiter picks and the server checks; there is no grade
status: accepted
date: 2026-11-24
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0005 · Each turn ends with one authored consequence the arbiter picks and the server checks; there is no grade

## Context

The arbiter graded each of an encounter's three turns, and the encounter as a whole, on a
five-level scale (catastrophe to triumph), and the server derived each turn's harm budget from
that grade. Bake-off round 3 (`server/eval-results/2026-11-24_0208_luna-low/grading.md`) showed
repeats of the same case splitting on the step from the facts to the grade more often than on the
facts themselves. The owner then decided that an encounter has no grade: each of its three steps
ends with one consequence, or none, picked from a list written for that encounter
(`concept/decisions.md`, "Consequences per step, no grade", 2026-11-24). He also decided that a
`rest` consequence makes a Spent member fresh at once, for the rest of that encounter.

The content, the episode schema, the server's harm rules, the prompt and the bake-off's scoring
were all built on the grade.

## Decision

- **Entries are content.** Each challenge has a core list of consequence entries, and each part
  variant may add its own; only the rolled variants' entries reach the encounter's list, as only
  their beliefs do (ADR-0004). An entry has an id in the one id space, a severity (good, bad or
  grave), an effect, the story words the player sees (`name`) and a line for the arbiter on what
  earns it (`when`). Each forbids variant carries exactly one grave entry, and no other part
  carries one.
- **The effects are a closed table in code** (`content.models.EFFECTS`): `rest`, `scout`,
  `item-gained`, `tend-waived`, `camp-job-gained`, `item-lost`, `camp-job-lost`, `wound` (bad or
  grave, with a card) and `lost` (grave). Each row says the severities it allows, what it falls on
  (a forward member, a carried item or the caravan) and the card or item it needs. The server must
  apply every effect, so a new effect is a row plus its handling.
- **Per turn the arbiter records facts, then picks.** Each judged turn holds what acted, the costs
  that fired, whether the ask stands met, partly met or unmet, one entry id or none, its target
  and a reason. One pick field per turn makes "at most one consequence per step" a property of the
  schema. There is no grade field anywhere, per turn or per encounter.
- **The server checks every pick.** `arbiter.enforce` clears a pick whose entry is not on the list
  or whose target `Encounter.targets_for` does not allow (an item spent on the ask is never a
  target). `arbiter.consequences` then walks the turns in order: a `spent` listed after a kept
  `rest` on its member is dropped; an entry picked again, an item lost twice, a rest on a member
  already fresh, a wound card laid twice on one member and a pick on a member already Lost are
  dropped; a grave pick stands only when the same turn's fired costs hold one of its target's that
  crosses the forbids, and is otherwise dropped with nothing in its place; the wound caps are
  unchanged, and a grave wound is outside them. Only the server decides who is Lost.
- **The bake-off judges picks.** A case expects, per turn, a list of acceptable kinds or entry ids.
  Gates 1 to 4 are restated on picks and kinds (`evals/gates.py`); gate 2's share of steady cases,
  `STEADY_CASE_SHARE`, is the owner's to set and starts at every case.

This narrows four earlier entries without superseding them. ADR-0001 holds: the schema stays
static and the server checks the ids; grades are no longer among its enums. ADR-0002 holds: one
call, and the server repairs and clamps; the clamp applies the grave rule and the wound caps
instead of turn budgets. ADR-0003 holds, with two lines of its Decision narrowed: the shared file
`consequences.yaml` is now `wounds.yaml`, holding only the generic wound cards, and consequence
entries replace consequence kinds in the id space. ADR-0004 holds and is mirrored: only the rolled
variants' entries reach the list.

The decision does not cover the run engine that applies the effects between encounters, the
client's aftermath page, or a server check that Spent fired; those wait for their own work.

## Consequences

- The player sees only what the crew gained and lost, in each entry's own words, and the
  aftermath list is built from the picks the server kept, so a dropped pick never appears in it.
- The arbiter's judgement is a choice among a few authored outcomes instead of a five-level scale,
  which is what round 3 showed repeats disagreeing on.
- Every outcome must be written: each challenge needs a core list and an entry on each asks and
  forbids variant, and each forbids variant's grave entry. A threshold can only end in a way its
  author foresaw.
- **Worse:** the run engine must implement every effect in the table before the game can apply
  them; until then the `Resolution` only reports them. A bad outcome the list does not hold cannot
  happen: in three shipped challenges the only bad entry loses an item, so a crew that carries
  nothing pays no price there.
- **Worse:** run folders from the grade era can no longer be rescored, since their records carry a
  grade; only their measured tokens still feed a new run's projection.
- **Revisit** if the bake-off shows repeats splitting on which entry to pick as they did on the
  grade, or if play needs consequences no authored list can foresee.

## Alternatives considered

- **Generic consequence kinds kept in a shared file, with per-challenge lists of them.** The lists'
  point is authored, encounter-specific story words; an effect table in code states the mechanics
  once.
- **Effects as data, with free-form names.** The server could not apply an effect it does not
  know, and a typo would show only in play.
- **Keeping a `cause` field for grave picks.** The target and the same turn's fired costs already
  say it; a second field that must agree with them is one more repair path.
- **Downgrading an uncaused grave pick to a bad entry.** That would be the server inventing story;
  dropping and counting it is the existing pattern.
- **The arbiter writing the aftermath's gained-and-lost list.** A pick the server dropped could
  still appear in it.
- **A grade the server derives from the facts** (the round-3 grader's remedy). Overtaken by the
  owner's decision to drop the grade.
