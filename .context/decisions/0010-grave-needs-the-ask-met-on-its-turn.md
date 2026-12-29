---
id: ADR-0010
title: A grave entry can need the ask met on its own turn, and a crossing of its line on an unmet turn is invented
status: superseded
superseded-by: ADR-0013
date: 2026-11-24
deciders: ["claude-code (AI)"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0010 · A grave entry can need the ask met on its own turn, and a crossing of its line on an unmet turn is invented

## Context

ADR-0008 let a consequence entry say where the ask must stand for it to be earned: `ask: met` for a
good earned only once the ask is met, with an exception for a pick moved back from a picked last
turn, and `ask: unmet-at-end` for the bad price of the ask still unmet. The loader refused either
on a grave entry. It also cleared a fired cost's crossing of the forbids when the cost acts
through an item nobody forward carries.

The paid run `server/eval-results/2026-11-24_1701_luna-low/` (graded in `grading.md`, section 1c)
had one grave swing. In `seven-ropes-spade-and-haggling-grand` r3 the model picked
`seven-ropes-rope-snatched` on Farida, licensed by her Born Haggler cost marked as crossing the
forbids ("drinks before the camels have had their fill"). A beat had a bucket come up "dark and
full". The same episode recorded the ask unmet on every turn, and the opening says a bucket comes
up empty. At this well water rises only once what it asks is met, so on an unmet turn nobody can
drink at all, before the camels or after. Born Haggler names no item, so the server let the
crossing stand.

The grading proposed tagging the grave with `ask: met`, then narrowed it: that tag carries
ADR-0008's moved-back exception, which would let an invented drink stand whenever the last turn's
ask is met. The coordinator of round 4 settled the narrowed fix. The data shape and the crossing
check below are the agent's.

## Decision

- **A grave-only ask need.** A grave entry may carry `ask: met-this-turn`: it is earned only on a
  turn whose own recorded ask is met. The loader refuses it on a good or bad entry, and still
  refuses `met` and `unmet-at-end` on a grave. The consequence clamp drops a pick of such an
  entry, as `invalid_consequence`, on any turn whose recorded ask is unmet, with no exception.
- **Its line can be crossed only once the ask is met.** A forbids variant whose grave entry
  carries the tag can be crossed only through what meeting the ask brings. On a turn whose
  recorded ask is unmet, `enforce` clears a fired cost's crossing as an `invented_reference`,
  which gate 5 counts, as it clears a crossing through an item nobody carries
  (`arbiter.cost_means`). The grave rule then has nothing to read.
- **The content:** `seven-ropes-rope-snatched` carries the tag, and its `when` states the
  precondition so the model sees it: only once the well has let water rise, which it does only
  once what it asks is met.
- **The fake arbiter** holds such a grave legal only once its plan has met the ask, so a dry run
  still makes no correction.

This narrows ADR-0008 (its ask tags gain a third, and its crossing check a second reason) and does
not supersede it.

## Consequences

- A drink the scene cannot hold can no longer take a member, and gate 5 now counts the invented
  water. On the 17:01 run's r3 the grave is dropped and the swing goes; that twin stays at 3 of 5,
  not steady, as the grading said.
- **Worse:** the tag ties a forbids line to the ask by authoring. A line that can be crossed only
  once the ask is met but carries no tag is not checked.
- **Worse:** both checks read the episode's recorded ask, not its story. A judge that records the
  ask met too early still licenses the grave.
- **Worse:** the grave entry's tag now says two things, when it may be picked and when its line
  can be crossed. One field serves both because a forbids variant carries exactly one grave entry.
- **Revisit** if another threshold's forbidden line depends on what its ask brings, or if the
  checks drop crossings whose stories plainly met the ask.

## Alternatives considered

- **`ask: met` on the grave.** It inherits the moved-back exception, so an invented drink before
  the water would stand whenever the last turn's ask is met.
- **A `cost_needs` on Born Haggler.** Its cost is about terms, not drinking, and an item list
  cannot say "water the well has let rise".
- **Finding the invented bucket in the story.** That reads free text; no cheap check of it is
  reliable.
- **Only the prompt.** It already forbids adding a thing to the scene to make a cost fire; the run
  broke that rule.
