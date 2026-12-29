---
id: ADR-0050
title: The client waits for a real health answer before any request, and after a failed action re-reads the run instead of sending it again
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [cost]
---

# ADR-0050 · The client waits for a real health answer before any request, and after a failed action re-reads the run instead of sending it again

## Context

Render's free plan puts the server to sleep after 15 minutes without a request, and waking takes
about a minute, during which a request may be held, refused or answered with an HTML page of the
host's. A Set out costs a paid model call and moves the run, so one that is sent again after its
answer was lost could tell, and pay for, a second threshold.

## Decision

- **One module knows whether the server answers** (`client/src/api/awake.ts`). For 14 minutes after
  its last answer it counts as awake and requests go straight out. After that every request but
  a telling's stream, which follows on a run just read, waits until `/api/health` answers as the app
  does; a page of the host's never counts. The site asks as
  soon as it loads, and an open run asks again while someone is at the page.
- **Only JSON is the app's answer.** Anything else means that nobody knows whether the request was
  taken.
- **An action is sent once.** Where its answer was lost, or the server says the run is not where the
  page has it, the client reads the run again and compares: it shows the run as it now stands, or
  says that the action did not reach the caravan and lets the player press again.
- **A telling lost to a restart** ends as an untold one does, with nothing gained or lost.

## Consequences

- The pages that need no server, the crew pick above all, work while it wakes.
- **Worse:** the first request after a pause costs one health check more.
- **Worse:** a player whose connection drops in the middle of an action has to press again.
- **Worse:** the sleep time is a constant in the client, taken from Render's documentation. Revisit
  it when the server changes plan or host.

## Alternatives considered

- **Sending again automatically:** could pay twice.
- **A key per action that the server remembers:** safe to send again, but another thing to store
  and prune per run, where the run itself already shows what was taken.
- **Keeping the server awake for everyone:** spends the plan's free hours on nobody.
