---
id: ADR-0004
title: Clues and rumours point at part variants, and their truth is derived from the roll
status: accepted
date: 2026-11-23
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0004 · Clues and rumours point at part variants, and their truth is derived from the roll

## Context

Each challenge has three part slots, each with three authored variants. One variant per slot is
rolled per run. A run carries 0-2 false rumours. The crew act on what they believe; only the
arbiter may know which beliefs are false.

## Decision

- **Every belief names a variant.** A clue sits under the variant it describes. A rumour names the
  id of the variant it points at.
- **Truth comes from the roll.** At assembly (`server/src/narrative_rogue/arbiter/encounter.py`),
  a belief is true when its variant was rolled. A scouted slot shows its rolled variant.
- **Only rolled variants reach the arbiter.** The `Encounter` holds only the rolled variants.
- **A false belief stays hidden from the crew.** It keeps the crew's wording and names the slot it
  speaks to, never the variant it points at. The arbiter's prompt marks it "false; known to you
  only".

## Consequences

- False rumours follow from the roll, with nothing flagged by hand, and the run engine inherits
  the same rule.
- The text of a variant that was not rolled never reaches a prompt.
- **Worse:** a belief can be false only by pointing at a variant of its own challenge that was not
  rolled. A rumour that is wrong about something no variant describes cannot be expressed.
- **Revisit** if content needs a rumour like that, or a run-wide false story arc (postponed in
  `concept/decisions.md`).

## Alternatives considered

- **Flagging false rumours by hand, per case or per run.** The flags would drift from the roll.
  Deriving truth from the roll also gives the run engine the rule for free.
