---
id: ADR-0014
title: Gate 5 tolerates inventions in at most 2% of ok episodes, none of whose drop changed a gain or loss
status: accepted
date: 2026-11-24
deciders: ["claude-code (AI)"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0014 · Gate 5 tolerates inventions in at most 2% of ok episodes, none of whose drop changed a gain or loss

## Context

Gate 5 failed an arm on any `invented_reference` or `invented_liability` correction in an ok
episode (ADR-0006, ADR-0008); ADR-0011 narrowed what counts as one and kept the bar at none. The
owner then decided "Invented details tolerated" (`concept/decisions.md`, 2026-11-24): up to 2% of
encounters may contain an invented detail, as long as it fails gracefully, the server dropping it
and it changing no gain or loss; an invention that changed a gain or loss is not tolerated; the
bake-off's gate 5 follows this.

The paid run `server/eval-results/2026-11-24_1834_luna-low/` failed gate 5 on one invention in 203
ok episodes, a beat's item at `stranger-at-the-fire-names-asked` r3 that moved no pick (graded in
`grading.md`, section 2). The grading proposed reading "changed a gain or loss" from the episode as
a whole: its enforced picks differing from its raw ones, or a grave dropped downstream. That
cannot tell an invention's effect from another correction's in the same episode, such as an
invalid pick cleared beside a harmless invented beat. The coordinator of round 5 asked for the
effect to be determined reliably at the point of the drop. The rule below is the agent's reading
of the owner's words.

## Decision

- **The server judges each invention where it drops it** (`arbiter.dropped_effect`). The outcome
  is what the player is shown: each pick that stands with its turn and target, who is Lost, and
  which carried items leave the loadout. For a dropped fired cost or item spent on the ask, which
  the consequence rules read, `enforce` keeps what puts it back; the server asks its rules for the
  outcome of the repaired episode and of the same episode with that one detail put back, and the
  drop changed a gain or loss when the two differ. A drop the rules never read (a beat or its
  item, target or close-up, an assessed, acted or lit piece, a debrief line) changed nothing.
- **The record keeps the judgement.** `Correction.moved_outcome` is true or false for an invention
  and None for every other kind; `CorrectionRecord` carries it into `calls.jsonl`, None for a line
  written before this round. `arbiter.corrections.INVENTIONS` is the one list of invention kinds
  the server and gate 5 both read.
- **Gate 5** passes when at most `MAX_INVENTED_SHARE` (2%) of the ok episodes hold an invention and
  none of those inventions changed a gain or loss. One that changed one fails the gate at any
  rate, and so does a share above 2%. Within the 2%, an invention whose effect was never judged
  leaves the gate `untested`, which is not a pass. The detail counts the episodes with an
  invention, with one that changed a gain or loss, and with one unjudged.

This narrows ADR-0011 (its gate 5 counted every gated episode against a bar of none) and does not
supersede it: its stale Spent, its cost-taken items and its trait-as-target repair hold as written.
Its note that ADR-0010's crossing check counts the invented full bucket no longer holds: that check
is gone, and the bucket is an eval measure now (ADR-0013).

## Consequences

- On a scratch copy of the 18:34 run, rescored, gate 5 reads `untested`: 1 of 203 ok episodes
  (0.5%) holds an invention, and its record predates the judgement. Re-enforcing that run's raw
  episodes under today's server finds the same one invention and that its drop changed nothing,
  so a run like it would pass.
- The gate now tells a graceful slip from a harmful one, which is the line the owner drew.
- **Worse:** each invention is judged alone. Two that change the outcome only together would each
  read as changing nothing; today's rules read fired costs by "any one of them", so none can, but
  a rule that needed two would break the judgement.
- **Worse:** a run folder from before this round can only reach `untested` on gate 5 when it holds
  an invention, though its other figures still rescore.
- **Worse:** an arm with up to 4 graceful inventions in 203 ok episodes now passes, where the old
  bar failed it on one.
- **Worse:** only what `enforce` drops is judged. An invention it cannot see, such as the 18:34
  run's invented step off the line of stakes, is still not counted.
- **Revisit** if the owner retunes the 2%, or if graceful inventions cluster on one case or one
  field.

## Alternatives considered

- **The grading's episode-level reading** (raw and enforced picks differ, or a grave was dropped
  downstream). It blames an invention for another correction's effect.
- **Reading an unjudged invention as unmoved.** Old runs would pass on an assumption the record
  cannot back.
- **Judging story drops by putting them back too.** The consequence rules never read those fields,
  so there is nothing for the judgement to find; enforce gives them nothing to put back instead.
- **Re-enforcing every raw episode at scoring time.** Scoring would judge an old run by a newer
  server than the one it ran under, and need the encounters for every score; the record of what
  the run's server did stays the gate's evidence.
