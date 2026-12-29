---
id: ADR-0030
title: Resting places are fixed content rolled onto the road, with a closed table of action kinds the run applies
status: accepted
date: 2026-11-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
---

# ADR-0030 · Resting places are fixed content rolled onto the road, with a closed table of action kinds the run applies

## Context

On 2026-11-28 the owner replaced the night before every threshold with resting places
("Resting places replace the night" in `concept/decisions.md`): after encounters 3 and 6 the road
brings the crew to a resting place with 4-6 actions of its own, the player takes up to 3 per visit,
some cost an item (items stay the only currency), and the actions gain items, learn about the
encounters ahead (now the only source of recon besides the rolled rumours), treat wounds, or teach
a new rite or custom. A run starts with a random 2 rites and 2 customs of the 6+6 and learns the
rest there. The places are a library of fixed content, generated before release like everything
else (K2: the arbiter only resolves encounters). The plan `.plans/resting-places.md` built this in
two phases; ADR-0029, the first, retired Spent and the night's consequence effects and kept the
night itself, with its watch jobs, asking and exchange in `run/night.py`, until this second phase.

The night stood on `RunState.night` and moved into each threshold's record. Its job slots came
from a position rule (a settlement after every third threshold). Exchange, moving an item between
members and the spares, lived in the same module although it has nothing to do with the night. The
owner chose, among the plan's questions, the visit open beside the next challenge with Set out
closing it (rather than a step of its own), and six places with two drawn per run uniformly. No
person's data is involved: places, actions and choices are fixed game content.

## Decision

A required list file, `resting_places.yaml`, holds `RestingPlace`s (`id`, `name`, `description`,
a `place.<id>` picture, 4-6 `RestAction`s), each action with `id`, `name`, `description`, `cost`
0 or 1 (any one spare item) and an `effect` from a closed union on `kind`: `trade` (`gains` 1-2
items, joining the spares), `recon` (`reveals` a `part` or a `clue`, `ahead` 1-3 thresholds; its
draw and record are ADR-0031), `tend` (`scope` `one` wound the player picks, or `all` the walking
members' wounds, become scars) and `learn` (`teaches` 1-3 rites or customs; the player picks one
the run does not know). Every place must offer a recon; the content checks hold `gains` to items
and `teaches` to rites and customs; places and actions are pieces in the one id space (ADR-0003).
`run/roll.py` owns where rests stand (`RESTS_EVERY = 3`: before every third threshold after the
first, positions 3 and 6 on the 8-road), samples distinct places from the seed's `rests` stream onto
`ThresholdRoll.rest`, and draws the start kit (`START_RITES`, `START_CUSTOMS`) into
`RunState.rites`/`customs`; everything else reads `road[i].rest`. `RunState.rest` is a `RestStop`
(`place`, `taken`, `closed`) whose taken actions are a union on `kind`, each with the item paid.
`run/rest.py`'s `take_action` applies one action or refuses with every problem found (no open
rest or a closed one, not this place's action or taken already, `ACTIONS_PER_REST = 3` reached,
the payment, the patient's wound, a piece already known, nothing left to reveal). The aftermath
opens the visit when the next threshold carries one and the run goes on, and moves it into that
threshold's record; an untold telling's Set out closes it. Exchange moves to `run/exchange.py`,
free at any time before the run ends. A Set out naming a rite or custom the run has not learned is
refused by the run; the arbiter's own check stays content-wide. The API takes
`POST /runs/{id}/rest/action` and `POST /runs/{id}/exchange`; `api/rest_views.py` projects the
place as offered, the road's rest marks (a place named only once reached) and History's visit
lines, building on `api/views.py`'s ADR-0021 projection.

## Consequences

- One closed table: a fifth action kind is a model, a case in `rest.py`'s two exhaustive matches,
  its view in `rest_views.py` and the client's union, and the type checks name every place it
  misses. The arbiter, its prompt and `PROMPT_VERSION` did not move.
- The places are content like the challenges: new ones need no code, and the six shipped are the
  agent's DRAFT for the owner's read.
- `resting_places.yaml` is required, so every setting folder, the test fixtures included, carries
  one; and a setting with too few places, rites or customs for a run is refused when a run is
  rolled.
- Saved runs from before this change no longer load (the owner allowed it).
- The book gains a Resting place spread and a Rest tab, open only while a visit is; the Challenge's
  left page writes out what the crew know where the night's actions stood. Both pages, and the
  Rest spread's actions, switch between whole and Read chip at a 1100px book, joining the pages
  ADR-0026 lists there, and the night's lanterns and job lines it listed are gone.
- Two of the six DRAFT places offer no tend, so about one run in fifteen can treat no wound; a
  wound now stays until a resting place heals it.
- In a 20-road rehearsal run of the harness the bots took 44 recons, 17 tends, 11 learns and 9
  trades and paid 59 spares while trades gained 14: spares, which every encounter's good now
  feeds, are what limits a visit.
- Where rests stand is a constant: a 15-road would put them at 3, 6, 9 and 12, and forks in the
  road (not built) would need their own rule. Revisit this entry when forks or a longer road are
  built, or when an action needs something other than a spare item or the four kinds.

## Alternatives considered

- **Actions as prose the arbiter applies** — the arbiter resolves encounters only (K2), and its
  outcomes would have no table the server can bound.
- **A price per action naming its item** — any spare pays, as Tend did; a named price would turn
  the spares into a shopping list the content has to keep balanced.
- **The visit as its own step with a *Move on* before the challenge is shown** — the player would
  trade and recon blind to what comes next, and it adds a phase to the run, the API and the router;
  the owner chose the visit open beside the next challenge.
- **A `kind` on the place itself (settlement, oasis, caravan)** — nothing branches on it.
- **Keeping the night's position rule in the night module** — the roll is the one place that
  shapes the road, and keeping it there avoids an import cycle between rolling and the rules.
