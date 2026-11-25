---
id: ADR-0020
title: A failed telling is retried on the same model at most three times, and an invalid detail is an invention as gate 5 counts it
status: accepted
date: 2026-11-25
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: narrative-rogue
themes: [ai-risk, cost]
---

# ADR-0020 · A telling is retried on the same model at most three times; an invalid detail is an invention as gate 5 counts it

## Context

The owner's "When the judge fails" (`concept/decisions.md`, 2026-11-24) says what is retried on
the same model (a transport error, a timeout, an unusable reply, an episode with two or more
invalid details one of which changed a gain or loss) and that there is no backup model
(ADR-0012). It does not say how often, nor what counts as an invalid detail.

## Decision

`run/telling.py`'s `tell`, per Set out, makes up to `MAX_ATTEMPTS = 3` calls of
`resolve_encounter`, each bounded by `ATTEMPT_TIMEOUT_S = 120`:

- **a timeout or transport error** (`engine.retry.is_retryable_error`) is retried after a pause
  of `RETRY_PAUSES_S = (1.0, 2.0)`, the doubling `retry_with_backoff` uses (not reused: its loop
  retries only exceptions, while a telling also retries a kept episode and publishes between
  attempts). The pauses are a keyword argument, so a simulator can pass none;
- **an `ArbiterFailure`** (a refusal, an unreadable, truncated or rejected reply) is retried at
  once;
- **any other error** (an auth error, a missing key under `ARBITER=live`, a bug) ends the telling
  at once as untold, logged with its traceback: it never succeeds on retry;
- **an episode is kept** with its invalid details dropped, unless it holds two or more and a
  dropped one moved an outcome (`Correction.moved_outcome`): then it is retried. An invalid
  detail is a correction of a kind in `arbiter.corrections.INVENTIONS`, the reading gate 5 uses
  (ADR-0014); misplaced real ids and shape trims are repairs, not inventions.

After the third failed attempt the threshold is untold: no state change but the spend, and the
player may Set out again. Every attempt counts as a call: at its reported cost, or as a call of
unknown cost when it reported no usage, timed out or failed in transport, never as free, as the
bake-off counts them. Each threshold's calls and spend are logged with the run's id.

## Consequences

- A threshold costs at most three calls; at Luna low's measured cost that is under a cent.
- **Worse:** `is_retryable_error` reads the error's text; a provider timeout worded "timed out"
  without "timeout" in it would end the telling at once. The provider SDK retries its own
  timeouts first, and the attempt's own timeout is always retried.
- **Worse:** until the beats stream (the plan's step 2), the player waits for the whole episode,
  and a retry adds a whole call before anything shows.

## Alternatives considered

- **Reusing `retry_with_backoff`:** it cannot retry a kept episode or publish between attempts.
- **Counting every correction as an invalid detail:** would retry repairs the server makes
  silently and gate 5 does not count.
