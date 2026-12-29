---
id: ADR-0054
title: Owner alerts go to ntfy from one entry point, throttled by one Postgres row per kind, without a settings page
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [cost]
---

# ADR-0054 · Owner alerts go to ntfy from one entry point, throttled by one Postgres row per kind, without a settings page

## Context

The owner wants a message on his phone when something fails and when somebody starts a game. The
server sleeps when nobody plays and forgets everything; two of them run side by side during a deploy.
Anyone can start runs, a bot included. Players are anonymous, and the game has no accounts. The
owner's guide for such alerts (his `ntfy` skill) asks for more than this game needs, among it an admin
page with a switch per kind.

## Decision

- **Three kinds:** a run was started, stories keep failing, the store is full. A push holds fixed
  words and counts, never a run id, a choice, a place or an error's text.
- **All silent** on the phone (ntfy's priorities 2 and 1), since visitors can set off every one.
- **Few:** the first ten runs and round totals each ping; other runs go into one count that replaces
  itself at most once an hour, 24 pushes a UTC day in all. Failing stories alert from the second in a
  row, a full store at the first refusal, each at most once in 24 hours. A story counts as failed when
  the player was not told it; one saved only at the second try was told.
- **One row per kind** in the table `alerts`, beside the runs. A pure function decides from that row
  and the time; the row is locked meanwhile, so two servers never push the same thing twice.
- **Off the request path:** `alerts.owner.Alerts` starts a task and returns. One alert at a time uses
  the database, each call gives up within seconds, and any failure is one line in the log, without
  the error's text, since the request to ntfy holds the topic and the token.
- **Only in production**, with a topic set and runs in Postgres. A development server that loads the
  owner's `.env` sends nothing.

What the owner's guide asks for and this leaves out:

- **No settings page**, so no switch, level or test button. A login for three silent messages is more
  to protect than it is worth. The first run after the deploy is the test; removing `NTFY_TOPIC`
  stops all alerts.
- **A push that fails is lost**, so a failure alert can stay silent for up to 24 hours. The same goes
  for one a shutdown cuts off.
- **No stored alerts and no "seen"**: a second outage within 24 hours of the last push is silent, even
  after a recovery.
- **No cap across the kinds:** their own limits add up to 26 pushes a day at most.
- **No hourly tick:** the last starts of a busy hour show up in the next message, whose total is always
  right. A round total past the day's 24 is not pushed.
- **The owner's own runs count**, since nobody is recognized.

## Consequences

- The owner hears that people play, and that stories fail, without opening a dashboard.
- **Worse:** nothing is sent while the database is down or when the server does not start; Render tells
  the owner about failed deploys only.
- **Worse:** another service learns when runs are started, and holds each message for about 12 hours. It
  learns nothing about who.
- **Worse:** whoever learns the topic can read the alerts and post to it.
- `httpx` is a dependency of the running server now, and it sends ntfy's token.
- A fourth kind needs its words, its rule and a caller. One that visitors cannot set off may be loud;
  the types then need the higher priorities.

## Alternatives considered

- **State in memory:** every wake of the server would send "the first run" again.
- **A push for every run:** a bot would fill the phone.
- **Counting the rows of `runs`:** they are deleted after 90 days.
- **The guide's full build:** the reasons are above.
- **A database module of its own for the shared connections:** two tables do not earn it yet; the
  ledger borrows the run store's pool.
