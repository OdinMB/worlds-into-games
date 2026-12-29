---
id: ADR-0040
title: An arbiter model built for a call has the provider SDK's retries off; the caller's loop is the only retry layer
status: accepted
date: 2026-11-29
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
themes: [cost, ai-risk]
---

# ADR-0040 · An arbiter model built for a call has the provider SDK's retries off; the caller's loop is the only retry layer

## Context

ADR-0020 set the telling's retry rule: per Set out, up to `MAX_ATTEMPTS = 3` calls of
`resolve_encounter`, each bounded by `ATTEMPT_TIMEOUT_S = 120`, and every attempt counted in the
run's spend as one call. Its consequences said that the provider SDK retries its own timeouts
first.

`arbiter/resolve.py`'s `_measured_call` built the live model with the output cap and the effort
only. The OpenAI SDK's default of two retries (on connection errors, timeouts, 408, 409, 429 and
5xx answers) therefore applied inside every attempt. One Set out could make up to nine requests
while the spend counted three, and the SDK's own backoff ran inside the attempt's 120 seconds.
The SDK does not report its retries to LangChain, so nothing could count them.

The bake-off's paid arbiter calls take the same path: `evals/runner.py` passes no model of its
own, and `evals/capped_call.py`'s `call_within_cap` retries a transport error or timeout with
backoff, reserving one worst case against the budget cap per attempt. An architecture review of
the codebase on 2026-11-29 found the gap.

Turning the SDK's retries off also drops its wait for a rate-limited or failing answer's
`Retry-After`. Reviewing the proposal on 2026-11-29, the owner kept it and asked that the retry
loops wait as the answer asks.

## Decision

A model that `resolve_encounter` builds for its call, when no `chat_model` is given, is built with
`max_retries=0` beside the output cap and the effort, so one attempt is one request. Retrying
belongs to the caller's loop alone: the game's telling (ADR-0020) and the bake-off's
`call_within_cap`. An injected model comes configured and is left as it is, and
`engine.llm.get_chat_model` keeps the SDK's default for other callers. The SDK's request timeout
stays at its default: the telling's `asyncio.wait_for` bounds an attempt. The bake-off grader's
model, which `evals/grader.py` builds for each call when none is given, follows the same rule:
`max_retries=0`, with `call_within_cap` its only retry layer.

Both retry loops wait as long as a failed request's `Retry-After` asks. After a transport error,
the pause before the next attempt is the loop's own fixed pause (the telling's 1 and 2 seconds,
`retry_with_backoff`'s doubling backoff for `call_within_cap`), or the error's `Retry-After`
where that is longer, up to 30 seconds (`engine.retry.pause_before_retry`,
`RETRY_AFTER_CEILING_S`). The headers are read as the OpenAI SDK reads them: `retry-after-ms`,
then `retry-after` in seconds, then `retry-after` as an HTTP date. An attempt's timeout, and an
error without a `Retry-After`, keep the fixed pauses.

This narrows ADR-0020 in two places. Its sentence that the provider SDK retries its own timeouts
first no longer holds. Its `RETRY_PAUSES_S` are now the shortest pause after a transport error,
which a `Retry-After` may stretch, also where a simulator passes no pauses. The rest of ADR-0020
stands.

## Consequences

- A threshold makes at most three requests, and each one counts in the run's spend; in a paid
  bake-off run, the budget cap reserves a worst case for every request it lets through.
- **Worse:** a brief provider failure (a 429 or a 5xx) that the SDK would have absorbed inside one
  attempt now costs a whole attempt. The telling pauses 1 or 2 seconds, or as long as the
  answer's `Retry-After` asks up to 30 seconds, and tries again; a third such failure leaves the
  threshold untold, though the player may Set out again.
- **Worse:** an answer whose `Retry-After` asks for more than 30 seconds is retried after 30, so
  the next attempt may meet the same limit and be used up too; the SDK honoured up to two minutes
  and did not retry beyond that. The two pauses a telling can make add at most a minute to its
  worst case of three 120-second attempts, a minute in which the player is shown nothing new; the
  browser's event stream waits, and resumes on its own if the connection drops.
- **Worse:** `engine.retry.is_retryable_error` now sees every transport error the SDK used to
  retry, so ADR-0020's caveat (an error worded outside its list ends the telling at once) is
  reached more often. Its statuses match the SDK's: 408 and 409 are retried with 429 and 5xx.
- Bake-off results recorded before this counted a request the SDK retried as one attempt; results
  after it count each request as its own attempt.
- **Revisit** if real play shows thresholds left untold by transport errors: raise `MAX_ATTEMPTS`
  or the pauses rather than turning the SDK's retries back on uncounted.

## Alternatives considered

- **Keep the SDK's retries and count them:** the SDK does not report its retries to LangChain, so
  neither the spend nor the bake-off's cap could see them.
- **`max_retries=0` as `get_chat_model`'s default for every tier:** it would also reach callers
  with no retry loop of their own; the override sits where the retry layer is known.
- **Turn them off on the game's path only:** `resolve_encounter` cannot tell the game from the
  bake-off, and both have a retry loop of their own.
- **Also pass an SDK timeout just under `ATTEMPT_TIMEOUT_S`:** `asyncio.wait_for` already cancels
  the attempt, and `arbiter/` cannot import the telling's constant (ADR-0017 runs the other way),
  so it would be a second number to keep in step.
- **Honour `Retry-After` up to the SDK's two minutes, or without a ceiling:** a telling could
  then wait minutes between attempts while the player is shown nothing.
