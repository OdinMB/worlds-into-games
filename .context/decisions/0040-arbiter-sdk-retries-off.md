---
id: ADR-0040
title: An arbiter model built for a call has the provider SDK's retries off; the caller's loop is the only retry layer
status: proposed
date: 2026-11-29
deciders: ["claude-code (AI)"]
context-repo: narrative-rogue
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

The code is in place, but the decision stays proposed until the owner reviews it: during a
provider hiccup a player can see a threshold left untold that the SDK's retries would have saved
(see Consequences), and a change a player may notice is the owner's call.

## Decision

A model that `resolve_encounter` builds for its call, when no `chat_model` is given, is built with
`max_retries=0` beside the output cap and the effort, so one attempt is one request. Retrying
belongs to the caller's loop alone: the game's telling (ADR-0020) and the bake-off's
`call_within_cap`. An injected model comes configured and is left as it is, and
`engine.llm.get_chat_model` keeps the SDK's default for other callers. The SDK's request timeout
stays at its default: the telling's `asyncio.wait_for` bounds an attempt. The bake-off grader's
model, which `evals/grader.py` builds for each call when none is given, follows the same rule:
`max_retries=0`, with `call_within_cap` its only retry layer.

This narrows ADR-0020 (the code already does): its sentence that the provider SDK retries its own timeouts first no longer
holds. The rest of ADR-0020 stands.

## Consequences

- A threshold makes at most three requests, and each one counts in the run's spend; in a paid
  bake-off run, the budget cap reserves a worst case for every request it lets through.
- **Worse:** a brief provider failure (a 429 or a 5xx) that the SDK would have absorbed inside one
  attempt now costs a whole attempt. The telling pauses 1 or 2 seconds and tries again, and a
  third such failure leaves the threshold untold, though the player may Set out again.
- **Worse:** the SDK's retry waited as long as a rate-limited answer's `Retry-After` asked; the
  telling's fixed pauses do not.
- **Worse:** `engine.retry.is_retryable_error` now sees every transport error the SDK used to
  retry, so ADR-0020's caveat (an error worded outside its list ends the telling at once) is
  reached more often. Its statuses match the SDK's: 408 and 409 are retried with 429 and 5xx.
- Bake-off results recorded before this counted a request the SDK retried as one attempt; results
  after it count each request as its own attempt.
- **Revisit** if real play shows thresholds left untold by transport errors: raise `MAX_ATTEMPTS`
  or the pauses, or honour `Retry-After` in the telling, rather than turning the SDK's retries
  back on uncounted.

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
