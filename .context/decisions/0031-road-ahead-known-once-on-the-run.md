---
id: ADR-0031
title: What the crew know of the road ahead is kept once on the run by threshold and shown for each threshold recon reached
status: accepted
date: 2026-11-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
---

# ADR-0031 · What the crew know of the road ahead is kept once on the run by threshold and shown for each threshold recon reached

## Context

Before 2026-11-28 the crew learned about a threshold only the night before it: Scout turned one of
its parts face-up and asking a member drew one of its clues, both held on the `Night` (its
`face_up` slots and member-keyed `HeardClue`s) and moved into that threshold's record once it was
crossed. `run.threshold` read them as the arbiter's `Beliefs` (clue ids, rumour ids, scouted
slots; ADR-0004), and `api/views.py` projected them for the threshold ahead only (ADR-0021).

The owner then made resting places, after encounters 3 and 6, the only source of recon besides
the rumours rolled with the road (ADR-0030). Two places serve eight thresholds, so a recon has to
reach thresholds beyond the next, and what it turns up must still hold when the crew arrive there
two or three thresholds later. The owner answered the plan's questions: a later threshold recon
reached shows its name and picture with what was learned (answer 2 (a)), and rumours stay as rolled
(3 (a)). In review the simplicity reviewer would have kept recon only on the visits and derived the
knowledge by walking them; the architecture reviewer would have kept it only on the run. No
person's data is involved.

## Decision

The run keeps what the crew know once, keyed by threshold and by the action that revealed it:
`RunState.face_up` holds `FaceUp(threshold, part, action)` and `RunState.clues` holds
`KnownClue(threshold, clue, action)`, read through `RunState.face_up_at`, `face_down_at` and
`clues_at`. A recon (`run/recon.py`) looks at the next `ahead` thresholds from the position, cut at
the road's end; a threshold counts while it still hides something (a face-down part, or an unheard
clue of a face-down part's rolled variant) and gets one reveal drawn from
`rng_for(seed, threshold, "recon", action_id)`, the part before the clue, never repeating what is
known; a recon whose window holds nothing is refused. `run.threshold` reads the entries for the
threshold at hand into `Beliefs` exactly as Scout and ask filled them, so the arbiter and its prompt
are unchanged. `api/views.py` sends, for the threshold ahead, its face-up parts and clue wordings
with the place each was heard at; and in `ahead`, for each later threshold recon reached, only its
challenge's id, name and picture with the face-up parts' facts and the clue wordings — not its
opening, signs or stakes, which the crew learn on arriving. History's recon lines select the same
finds by action through the same helpers. This extends ADR-0021, which still holds whole: no view or
event carries a variant id, a `why`, a clue id or which part a clue speaks to for a threshold not
yet crossed, nor anything of a later threshold recon did not reach, nor a resting place's name
before the crew reach it; the leak test plays a real road to a resting place offering both kinds of
recon reaching later thresholds and scans every view and event.

## Consequences

- One record of what was revealed and by whom: the arbiter's beliefs, the threshold ahead, the road
  ahead and History all read it, by threshold or by action, with nothing stored twice.
- The arbiter needs nothing new, and `PROMPT_VERSION` did not move with this phase.
- Every reader must filter by threshold; the run's accessors and two shared view helpers keep that
  in one place each, and a reader that forgets the filter would hand the arbiter or the player
  another threshold's knowledge. The leak test guards the views, not the arbiter's beliefs, which
  `test_run_threshold.py` covers.
- The record grows over a road and is never trimmed (a few entries per visit); a part turned
  face-up leaves its earlier clues in the record, moot but kept.
- The plan's text gave a later threshold its whole challenge core; the build sends only name and
  picture, the owner's answer 2 (a) read strictly.
- Revisit when knowledge can be wrong or lost (false clues from a place, a consequence that makes
  the crew forget), or when recon reaches past a fork in the road.

## Alternatives considered

- **Recon kept only on the visits, the knowledge derived by walking them** — two readers need it by
  threshold, and both would walk every visit and its draws; keeping it on the run costs one field
  (`action`) for who revealed it.
- **Knowledge kept in a separate copy per threshold beside the visits' record** — two records of
  one fact, which can drift.
- **Recon reaching only the next threshold** — four of eight thresholds would then be known only by
  rumour, and the second resting place could tell nothing of the last road but one threshold.
- **Sending a later threshold's whole core (opening, signs, stakes)** — more than recon learned; the
  owner chose name and picture with what was learned.
