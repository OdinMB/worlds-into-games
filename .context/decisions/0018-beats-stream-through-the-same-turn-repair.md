---
id: ADR-0018
title: Beats stream to the player as each is written, through the same incremental turn repair the whole episode uses, and are held back only when a detail the judgement dropped moved the outcome
status: accepted
date: 2026-11-25
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: narrative-rogue
themes: [ai-risk, cost]
---

# ADR-0018 · Beats stream as each is written, through the same turn repair the whole episode uses

## Context

The owner's firm wait limit (`concept/decisions.md`, "Wait before an episode": at most about 15 s
from committing the loadout to the first beat) was set on Luna low's streamed first beat (bake-off
p50 8.7 s, p95 11.4 s). The whole episode takes p50 13.4 s, p95 17.0 s, max 20.2 s, and a retry
adds a whole call (ADR-0020), so waiting for the whole episode breaks the limit at p95. The server
must never show a detail it later drops, nor a story it later retries for a moved outcome.

The episode's JSON is written judgement first (`arbiter/episode.py`), and the judgement decides
every gain and loss before the first beat exists. Of what `enforce` drops as invented, only a fired
cost or an item spent on the ask can move an outcome (`arbiter/dropped_effect.py`).

## Decision

- **An incremental reader**, `EpisodeReader` (`arbiter/episode_stream.py`), is fed the call's
  visible text (`engine.streaming.visible_text`) and reports each part the moment its JSON closes:
  the judgement, a turn's title, each beat, the end of each turn. `first_beat_offset` is the same
  scanner, so the bake-off's first-beat timing and the game read the stream alike.
- **`LiveEpisode`** (`arbiter/live_episode.py`), a callback handler beside `StreamTimer` on the
  arbiter's streamed call (`resolve_encounter(live=...)`), repairs the judgement when it closes
  (`enforce_judgement`) and clamps it (`clamp_judgement`) exactly as `enforce` does, then passes
  each beat through a `TurnRepair` (`arbiter/enforce_story.py`), the one per-turn story repair that
  `enforce_turn` also composes. Each kept beat is published as it arrives, and each turn's end with
  the consequence that stands for it (`applied_from_judgement`).
- **The enforce split.** The story repairs move to `arbiter/enforce_story.py` and the shared log,
  list helpers, limits and `EpisodeRejected` to `arbiter/repair_log.py`; `enforce.py` keeps the
  judgement checks and `enforce()`'s composition. The only change in behaviour: corrections within
  a turn are ordered beat by beat (which corrections there are, and gate 5's count, are unchanged).
- **Held back** (nothing more of the attempt is shown) when the judgement dropped an invented fired
  cost or spent item whose drop moved the outcome (narrowed 2026-11-26, see "Revised"), since
  keeping or retrying needs the whole episode's inventions (ADR-0020), or
  is not whole (it does not validate, or has other than three turns), or a story part comes before
  the judgement. A held-back story is shown once the episode is complete and kept.
- **The whole episode stays the authority.** When the call returns, `resolve_encounter` enforces
  the whole episode as before; what streamed equals `parts_of` of that result, because both ran the
  same units on the same text (held by `test_arbiter_live_episode.py` over fixture episodes and the
  rehearsal arbiter).

Settled in implementation by the agent, within the confirmed decision (not in the plan's text):

- A beat that arrives before its turn's title, a second judgement or title, and a failure inside the
  handler hold back too; a turn that keeps no beat ends what is shown (`enforce` rejects it).
- A kept attempt then publishes what of `parts_of` the player has not seen: nothing after a whole
  stream, the rest after a hold-back mid-story, all of it after one that showed nothing. Should what
  streamed not be how the kept episode begins, the server logs an error, sends `retold` and tells
  the kept episode from its start.
- `retold` is sent as soon as an attempt that showed parts fails, so also before a telling ends
  untold, and the player never keeps a story with consequences that did not happen.

## Consequences

- The first beat reaches the player while the call is still writing the rest; the wait to it is
  the provider's first-beat time, not the whole episode's.
- The prompt, the schema and the consequence rules are unchanged, so the bake-off stays valid.
- `enforce.py` drops from about 650 lines to about 350, most of them its docstring; a second
  composition of the turn pipeline cannot drift from the first, since there is only one.
- **Worse:** a judgement whose dropped invention moved the outcome waits for the whole episode,
  since keeping or retrying it needs the episode's whole invention count. (Until 2026-11-26 every
  judgement with an invented fired cost or spent item waited, even when its drop moved nothing;
  see "Revised".)
- **Worse:** a failure mid-story shows the player a story that then restarts (`retold`): the
  owner's placard, "The teller loses the thread, and begins again" (the plan's question 16).

## Revised 2026-11-26 (by the agent, a follow-up the step 2 notes named)

The hold-back for an invented fired cost or spent item narrows to a drop that **moved the
outcome**. The rules that decide the outcome read only the judgement, so `enforce_judgement` now
judges each drop's effect (`arbiter/dropped_effect.py`, which works on the judgement alone) and
reports whether one moved it. A drop that moved nothing leaves the episode kept however many
inventions it holds (ADR-0020), so its story streams at once; only a drop that moved an outcome
still waits for the whole episode. What streams still equals what the kept episode shows.

## Alternatives considered

- **Waiting for the whole episode** (Simplicity's proposal while planning): breaks the firm wait
  limit at p95, and every retry adds a whole call before anything shows. It was built first, as the
  milestone's step 1, and kept as the path a held-back telling takes.
- **A second composition of the turn repair inside the live episode:** two pipelines that must stay
  equal by hand; the split makes them one.
