---
id: ADR-0064
title: Both games run on one site and one server, and each run names its world
status: accepted
date: 2026-12-30
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [handover]
---

# ADR-0064 · Both games run on one site and one server, and each run names its world

Replaces one part of ADR-0052: that `SETTING` chooses the one setting a server plays. It now narrows a
server to one world, and without it the server holds the site's. The rest of ADR-0052 stands as ADR-0059
left it.

## Context

The owner wanted the overview to start two games, Salt Caravan and a heist. A server played one world,
and a stored run did not say which. The server is on Render's free plan: it takes about a minute to
wake, and the whole workspace has 750 free hours a month. The runs are in one table of a database shared
with other projects, whose SQL only the owner runs. The site and the server deploy one after the other,
so for some minutes a new page can meet an old server, or an old page a new server.

## Decision

One address, one server, one database for both games.

- `worlds/site.json` lists the site's games: each world's folder and the address it is played at. A
  server without `SETTING` holds these worlds, and does not start if one of them cannot be played. With
  `SETTING` it holds that world alone.
- A run keeps its world's name, `RunState.world`. A stored run without one is Salt Caravan's, and Salt
  Caravan's runs are stored without it. That default is a constant of its own, a fact about stored runs.
- A page names its world in the address where it starts a run (`POST /api/runs?world=…`). Without it the
  server's first world is meant. A world the server does not hold answers 404 and asks for patience.
- Every route that loads a run gets the run's content with it (`api/loaded_run.py`), and answers 409 for
  a run of a world the server does not hold, changing nothing.
- The stores know no content. That a run was rolled on other content is found where its world is looked
  up.

The limit on stored runs, the spend cap per run and the owner's alerts stay as they were, counted over
both games.

## Consequences

- One server wakes for both games, there is one set of legal pages, and no SQL was needed.
- Either version of the server reads Salt Caravan's runs, so this change alone can be rolled back.
- **Worse:** a failure or a bad deploy stops both games, and one broken world keeps the server from
  starting. Render then keeps the last good one running.
- **Worse:** both games share the 5,000 stored runs and the alert counts, so an alert does not say which
  game it is about.
- **Worse:** each start reads every world: about 0.3 to 0.5 s more for a second one on the owner's
  machine, and more on Render's.
- **Worse:** once the second game is online, the server cannot go back to a version from before this one:
  it would ignore the world in the address and start a Salt Caravan run.
- Revisit if one game's players crowd out the other's, or if the worlds become so many that the server's
  start is felt.

## Alternatives considered

- **A second site and server for the heist:** a second minute of waking for whoever changes games, twice
  the free hours, a second set of legal pages to keep alike, and a second login or schema on the shared
  database.
- **Two sites on one server:** the legal pages twice, and calls across origins.
- **The world in the request's body:** a server from before this change refuses a field it does not know,
  where it ignores an unknown parameter.
- **A column for the world in the table:** needs SQL on the shared database, and nothing queries by it.
