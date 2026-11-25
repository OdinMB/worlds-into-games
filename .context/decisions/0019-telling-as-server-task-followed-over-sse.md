---
id: ADR-0019
title: A telling runs as a server task owned by one Tellings registry, followed over server-sent events replayable from its first event, and nothing is saved until it ends
status: accepted
date: 2026-11-25
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: narrative-rogue
themes: [ai-risk, cost]
---

# ADR-0019 · A telling is a server task, followed over server-sent events, and nothing is saved until it ends

## Context

A model call must not die with a browser tab: it is paid for (ADR-0020 counts every attempt), and
the owner's wait limit is measured from Set out. A reload mid-story must pick the story up again.

## Decision

- **Set out hands the telling to `Tellings`** (`api/tellings.py`), built in the app's lifespan
  and held on `app.state`. It holds, per run, the `asyncio` task (a strong reference, so it is
  never collected mid-call) and the latest `TellingFeed` (`api/feed.py`), kept until the run's
  next Set out, and answers whether a run is being told. `start` is synchronous, so checking that
  no telling runs and starting one cannot interleave with another Set out on the event loop.
- **The task** runs `run.telling.tell`, then `apply_resolution` on a kept episode or
  `record_spend` on an untold one, saves the run, publishes `told` or `untold` with the run view,
  and closes the feed. Any exception on that path is logged with its traceback and published as
  `untold` (failure `error`) with the run as last saved, so no listener hangs and no run is stuck
  being told. On shutdown `Tellings.close()` cancels and awaits every task.
- **`GET /api/runs/{id}/telling`** streams the feed as server-sent events from its first event,
  or after `Last-Event-ID` when a browser's `EventSource` reconnects; once the feed is closed and
  the listener has its last event it answers 204, which stops `EventSource` reconnecting. The
  client also closes its `EventSource` on `told` or `untold`. SSE is written by hand on a
  `StreamingResponse`: no new dependency.
- **The run file changes only when the telling ends**, so a restart mid-story leaves the run at
  its night with nothing lost but the call.

## Consequences

- A closed tab does not stop the telling; its outcome is applied and saved, and the reopened page
  follows the feed from its first event.
- The plan named a per-run lock beside the task; with a synchronous `start` on one event loop it
  would guard nothing, so there is none. A second server process would need one, and a shared
  store, anyway.
- **Worse:** the feed lives in memory, so a restart mid-story loses the story told so far (the
  run itself is untouched), and a reconnect after a restart gets 404 and reloads the run.

## Alternatives considered

- **A POST whose response is the stream:** the call dies with the connection, and a reload loses
  the story.
- **WebSockets:** two-way, which nothing here needs.
