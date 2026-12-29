---
id: ADR-0008
title: The server checks a crossing against the thing its cost needs and a pick against the recorded ask
status: superseded
superseded-by: ADR-0013
date: 2026-11-24
deciders: ["claude-code (AI)"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0008 · The server checks a crossing against the thing its cost needs and a pick against the recorded ask

## Context

ADR-0005 made the server check every pick: it must be on the list, fall on a target the entry
allows, keep once per encounter and the wound caps, and, for a grave pick, have a cost of its
target's in the same turn that crosses the forbids. What made the cost cross, and whether the
pick agrees with the ask the same episode records, the server took on trust. The paid run
`server/eval-results/2026-11-24_1533_luna-low/` (graded in `grading.md`) showed both trusts
broken, and two repairs miscounted:

- **A crossing through a thing nobody carried.** The run's one grave swing,
  `empty-waystation-paying-our-way-plain` r4, had Daoud's Iron-Faith "lay his knife against the
  keeper's shut door", marked as crossing the forbids. Daoud carried nothing. Only what the
  forward members carry is in the scene (the owner's "Only the loadout acts",
  `concept/decisions.md`), and the prompt already said so, but nothing in the server checked it.
- **Picks against the recorded ask.** Six picks contradicted their own episode: a good that the
  list earns only once the ask is met, picked on a turn recorded as unmet (five times), and the
  price of the ask still unmet at the end, picked in an episode whose ask was met (once).
- **A shortened entry id.** `seven-ropes-goodwill` for `seven-ropes-wells-goodwill` was cleared
  as an invalid pick, which cost a call a real good its story told.
- **Merges counted as repairs.** 985 of the run's 1003 `liability_as_piece` corrections were the
  model naming a member and then that member's trait beside them, which the server merges into
  the member's entry. They buried the real repairs in the corrections headline.

The coordinator of round 3 settled these fixes; the data shapes and the rules below are the
agent's.

## Decision

- **A cost names the things it acts through.** A trait or scar whose cost needs a thing lists the
  items it acts through (`Trait.cost_needs`, checked at load to name items). Daoud's Iron-Faith
  lists the iron items, `hem-needle` and `iron-spade`. When a fired cost crosses the forbids and
  no forward member carries one of its items, `enforce` clears the crossing as an
  `invented_reference` (gate 5 counts it), and the grave rule then drops the pick it licensed.
  The cost still fires.
- **An entry says where the ask must stand.** A consequence entry may carry `ask: met`, for a
  good earned only once the ask is met, or `ask: unmet-at-end`, for the bad price of the ask
  still unmet by the end; the loader refuses either on the wrong severity. Every core entry whose
  `when` begins "Only once what … is met" carries the first, every core price of an unmet ask the
  second. The consequence clamp drops, as `invalid_consequence`, a `met` pick on a turn whose
  recorded ask is unmet, and an `unmet-at-end` pick on a turn whose ask is met or in an episode
  whose last turn's ask is met. One exception keeps the check in line with the prompt's placement
  rule, which moves an entry about how the encounter ends back from a picked turn 3 to the latest
  turn left without one: a `met` pick on an unmet turn stands when the last turn's ask is met and
  every later turn has its pick. Two cases need it (`wadi-wedding-whistled-till-dawn`,
  `stranger-at-the-fire-watch-over-the-guest`), whose asks are met only at first light and whose
  tagged good falls on turn 2.
- **A pick that shortens one entry is repaired.** An unknown pick whose words, two or more, are
  one entry id's words in order with some left out is replaced by that entry, as a
  `misplaced_id`. One that matches no entry or several stays an invalid pick.
- **Merges are bookkeeping.** A member's own trait, scar, wound or Spent named beside the member
  and merged into the member's entry is recorded as `liability_merged`. The bake-off counts it
  apart from every correction (`evals.gates.BOOKKEEPING_CORRECTIONS`), on a line of its own in the
  summary, outside the corrections table and gate 5's detail.
- The fake arbiter follows the same rules (`evals.fake_picks`), so a dry run still makes no
  correction.

This narrows ADR-0005 (its server rules gain the two checks) and ADR-0006 (its id repairs gain the
shortened pick, and its `liability_as_piece` loses the merges). Neither is superseded.

## Consequences

- A grave pick now needs a cost that could have crossed with what the crew actually carry, so an
  invented knife can no longer take a member. Gate 5 sees such an invention.
- The aftermath can no longer hold a gain the episode's own ask contradicts.
- The corrections headline shows real repairs; the merges stay visible beside it.
- **Worse:** `cost_needs` names items, not a kind of thing. A new iron item must be added to
  Iron-Faith's list by hand, or the server will refuse crossings through it.
- **Worse:** a judge that records the ask met too early keeps a `met` pick the story does not
  bear out. The check reads the episode's own record, not the story.
- **Worse:** the exception reads only where the picks sit, not why: a `met` good picked on an
  unmet turn ahead of picked later turns stands whenever the ask is met by the end, even when the
  judge placed it early rather than moved it back.
- **Worse:** the asks variants' own entries carry no `ask`, since their `when` is the ask itself;
  a pick of one on an unmet turn still stands.
- **Revisit** if another cost needs a thing no item provides (Daoud's Short Temper reaches for a
  salt-cutter's knife, and no item is a knife), or if the ask check drops picks whose stories
  plainly met the ask.

## Alternatives considered

- **Tags on items (`iron`, `blade`) and a needed tag on the cost.** Better when many items share
  a kind; today one cost needs a thing and two items serve it, so a list of ids is the smaller
  concept.
- **Counting the invented crossing apart from gate 5.** It is an invented thing, the exact kind
  of invention gate 5 exists to see; the grading listed it among the inventions gate 5 missed.
- **Deriving the ask an entry needs from its `when` wording.** A wording change would silently
  change a server rule; an authored field is checked at load.
- **Checking only the pick's own turn for an `unmet-at-end` price.** A price picked on turn 2 in
  an episode whose ask is met by turn 3 contradicts the end it names.
- **Moving the ask's own entry to turn 2 instead, in the prompt and the two cases.** The ask's
  own entry is the one whose fact holds at the end; putting it before the turn that meets the ask
  tells the encounter's outcome before it happens, and the prompt would need a second placement
  rule that ranks one end-of-encounter entry over another.
- **Fuzzy matching for every unknown pick.** It would guess. Only words in order matching exactly
  one entry are repaired.
