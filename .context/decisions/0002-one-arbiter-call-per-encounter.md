---
id: ADR-0002
title: One arbiter call per encounter; the server repairs and clamps instead of re-rolling
status: accepted
date: 2026-11-23
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
themes: [ai-risk, cost]
---

# ADR-0002 · One arbiter call per encounter; the server repairs and clamps instead of re-rolling

## Context

The game makes exactly one model call per encounter. A retry would double both the cost and the
player's wait. The owner's decisions (`concept/decisions.md`) give the server, not the arbiter,
four jobs:

- the harm budget per turn;
- the wound caps;
- the catastrophe rule;
- deciding who is lost.

Providers bill a failed call's tokens too, so a failure still costs money.

## Decision

`resolve_encounter` (`server/src/narrative_rogue/arbiter/resolve.py`) makes one
`generate_structured` call on the model it is given:

- `max_attempts=1` and an output cap of 8,000 tokens;
- no retry after a failed validation;
- no fallback to another model.

A parsed episode goes through `enforce` and the harm clamp, and every change is recorded. The
server then computes who is Lost. The result is a `Resolution`, which carries the call's usage and
cost.

Four cases fail, each raised as an `ArbiterFailure` carrying its kind, stop reason, usage with cost,
and timing:

- a refusal;
- unparseable output;
- truncated output;
- an episode that cannot be repaired: not exactly three turns, or a turn left without beats.

Transport errors propagate unchanged. Routing a refusal to the backup model is the job of the
game's future API caller, which calls `resolve_encounter` again with `backup=True`.

## Consequences

- Cost and wait are bounded at one call per encounter.
- A failed call's tokens still count toward cost and the spend caps.
- Harm limits hold whatever the model writes.
- **Worse:** an unrepairable episode leaves the encounter unresolved. The caller must handle
  `ArbiterFailure` (fallback order: the backup model, then saving the run).
- **Worse:** repairs can leave an episode thinner than the model wrote it; the corrections record
  by how much.
- **Revisit** if the chosen arm fails the bake-off's validity gate (at least 99% well-formed), or if
  rejected episodes become frequent in play.

## Alternatives considered

- **Retry when validation fails.** `generate_structured` supports it, but a retry doubles the cost
  and the wait, and most problems have a defined repair.
- **Fall back to the backup model inside `resolve_encounter`.** That would hide the second call's
  cost from the caller. Bake-off arms must also never fall back, so each arm measures one model.
