---
id: ADR-0037
title: Each crew member brings one fixed starting item, named in content, and a run starts with no spares
status: accepted
date: 2026-11-29
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
---

# ADR-0037 · Each crew member brings one fixed starting item, named in content, and a run starts with no spares

## Context

Until this change `run/roll.py`'s `new_run` drew a run's starting items from the seed's `items`
stream: `CREW_SIZE + SPARES`, five and three, distinct items of the setting's sixteen, the first
five handed to the crew in roster order and the other three laid among the spares; a setting with
fewer than eight items could not roll a run. Which item a member held was therefore unknown until
the run was rolled, and the crew pick (the owner's "Starting crew", 2026-11-25), which comes before
the roll, could not show it. Since ADR-0030 items have been the only currency at a resting place,
and only a spare could pay there, so the three starting spares paid for the first visit.

After his play session of 2026-11-29 the owner asked that every crew member bring exactly one item
of their own and that a run start with only what its crew bring, no spares, together with a cut to
two gifts each (`concept/decisions.md`, "Crew: two gifts and one starting item each", his
decision). How to carry it out was left to the plan `.plans/book-polish-and-two-gift-crew.md`
(Phase 2), written by Claude Code. No person's data is involved: crew, items and seeds are fixed
game content and the run's own randomness.

## Decision

Each crew member names the item they bring in content: `CrewMember` has a required
`starting_item: Id`, which the content checks (`content/checks.py`, `_dangling_references`) hold to
an item of the setting, so a member naming no item, or a rite, is refused at load with its path.
`new_run` gives each of the five, picked or drawn from the seed, their own `starting_item`, and
starts the run with no spares; `SPARES`, the `items` stream and the "a run needs N items" refusal
are gone. The shipped ten name ten different items, the agent's draft for the owner's read
(nothing checks that they differ), and the other six items reach a run only through resting places
and encounters. The catalogue sends each member's item (`CrewMemberView.starting_item` in
`api/views.py`), and the crew pick shows it under each picked member. The same change holds
`CrewMember.traits` to exactly two, which is the owner's content decision and not part of this
one. The run file's shape is unchanged. How a resting place is paid once there are no spares is
ADR-0038.

Taken in the plan `.plans/book-polish-and-two-gift-crew.md`, whose decisions Odin Mühlenbein
confirmed on 2026-11-29.

## Consequences

- The crew pick decides the items: a run starts with five items, all carried, and which five
  depends on whom the player picks. The pick page shows them before the roll.
- **Worse: the first resting place is harder to use.** Three spares used to pay for the first
  visit. Now, unless encounters have given items (every good consequence is one), each priced
  action there costs a member their carried item, and that member walks into the next threshold
  empty-handed. Under ADR-0030's cost rule, only a spare paying, every priced action at the first
  visit would have been disabled; ADR-0038 lets a carried item pay.
- **Worse: the start no longer varies with the seed.** The same five members always start with the
  same five items, and six of the sixteen items never start a run.
- A threshold whose hook knows an item carried forward now depends on whom the player picked.
- Trades still grow the stock when they gain two items for the one paid.
- Saved runs still load: the run file's shape did not change, so they load with the content-hash
  warning, their items as drawn.
- Measured: in a 20-road rehearsal run of the harness after the change, 15 roads arrived (16 in the
  last such run before it), and the bots took 85 rest actions (45 recon, 19 tend, 13 learn, 8
  trade; 81 before: 44, 17, 11, 9) and paid 61 items, with no refusals.
- Revisit if playtests show the first resting place going unused, if picking a crew turns on their
  items more than on the members themselves, or if the roster outgrows the items: a member whose
  item another already brings would need a rule, two copies or a check that they differ.

## Alternatives considered

- **Keep drawing five held and three spare from the seed** — the pick page could not show a
  member's item, and the owner asked for a run to start with only what its crew bring.
- **Keep drawing items, but per member at the pick** — the items would still come from the seed,
  so the pick page could not show them before the roll.
- **A separate start-kit file mapping members to items** — a second place to keep in step with the
  crew.
