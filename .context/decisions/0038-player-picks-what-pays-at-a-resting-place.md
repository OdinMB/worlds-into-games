---
id: ADR-0038
title: A resting place's price is paid with any spare or carried item the player picks
status: accepted
date: 2026-11-29
deciders: ["Odin Mühlenbein"]
context-repo: worlds-into-games
---

# ADR-0038 · A resting place's price is paid with any spare or carried item the player picks

## Context

ADR-0030 priced a resting place's actions at nothing or one item, "any one spare item":
`run/rest.py` refused a priced action unless the item paid lay among the spares, and the client's
*Paid with* picker listed only the spares, under the cost word *a spare*. A member's carried item
could pay only after the player put it down among the spares on the Crew spread (exchange, free at
any time, `run/exchange.py`). ADR-0037 then started a run with no spares, so at the first resting
place, unless an encounter had given an item, every priced action would have read *nothing to pay
with*, with no hint that a member had to put their item down first.

The plan `.plans/book-polish-and-two-gift-crew.md` (Phase 2), written by Claude Code, drafted a
fixed rule: a spare pays first, else the first walking member in crew order who carries the item,
whose hand empties. It rejected a `payer` field on the request as more interface for a choice the
player could already steer by exchanging. On 2026-11-29 the owner changed that in session: the
player, not a rule, chooses whose hand empties, and the request names the payer. The plan's
confirmation line, by Odin Mühlenbein on 2026-11-29, names this as one of his two changes, and
`concept/decisions.md` records it in his entry "Crew: two gifts and one starting item each". No
person's data is involved: items, crew and choices are fixed game content and the run's own
record.

## Decision

A priced action is paid with any spare or any item a walking member carries, as the player picks.
`run/rest.py`'s `TakeAction` names the item `paid` and, for a carried item, its `payer`: with no
payer, one copy leaves the spares; with a payer, that member must be walking and carry `paid`, and
their hand empties. A free action refuses both `paid` and `payer`. One helper pair in
`run/exchange.py`, `giving_up_problems` and `given_up` (a holder of None meaning the spares),
checks and takes the copy; `rest.py` pays through it, and `exchange`, which swaps rather than
removes, keeps its own lookup. The client's *Paid with* picker (`rest/restPicker.tsx`,
`rest/restFlow.ts`, `items/holding.ts`'s `paymentOptions`) lists each kind of spare once, then
every walking member's carried item with its carrier's picture and *carried by <Name>*, one option
per carrier, and always asks, even with one option, so no item is spent unseen. *nothing to pay
with* shows only when there is no spare and nobody walking carries anything, and the cost word is
*an item*. A taken action still records only the item paid, not the payer, so History's visit line
(*paying the …*) and the run file's shape are unchanged. The harness bot, which needs some rule,
pays with the first spare, else with the item of the first walker in crew order who holds one. This
narrows ADR-0030: its cost rule, "any one spare item", becomes any one item the crew hold, as
ADR-0032 narrowed its draw; the rest of ADR-0030 stands.

Taken by Odin Mühlenbein in session on 2026-11-29, as a change to the plan
`.plans/book-polish-and-two-gift-crew.md`, whose confirmation line records it.

## Consequences

- With no starting spares, the first resting place's priced actions stay open: any member's item
  can pay, and the player sees whose hand empties before choosing.
- **Worse:** paying asks one more choice than a fixed rule would, and the picker grows with the
  crew: up to the spares' kinds plus one line per walking carrier, the same item listed once per
  carrier.
- **Worse:** the request and the server carry a second field, `payer`, with its own refusals (a
  payer who stayed behind, or who does not carry the item, or a payer named for a free action), and
  the client's options must keep matching what the server takes.
- **Worse:** the run does not record who paid, so History cannot tell a spare paid from a member's
  item given up; a later need to show it changes the run file's shape.
- The harness bot's rule is its own and not the game's, so the simulations measure one way of
  paying, not the player's choices.
- Revisit if playtests show players wanting a quicker default, if the picker grows too long with
  more spares or a larger crew, or if History or the arbiter should know whose hand emptied.

## Alternatives considered

- **A spare first, else the first walking carrier in crew order (the planner's draft)** — no extra
  field and no extra choice, but a rule, not the player, would decide whose hand empties; the owner
  turned it down.
- **Leaving ADR-0030's rule, only a spare paying** — with no starting spares every priced action at
  the first resting place would be disabled until the player found the Crew spread's *Put it down*.
