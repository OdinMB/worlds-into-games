---
id: ADR-0011
title: Gate 5 counts a stale Spent apart, lets a fired cost handle another member's item, and repairs a trait as a target
status: superseded
superseded-by: ADR-0029
date: 2026-11-28
deciders: ["claude-code (AI)"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0011 · Gate 5 counts a stale Spent apart, lets a fired cost handle another member's item, and repairs a trait as a target

## Context

Gate 5 fails an arm on any `invented_reference` or `invented_liability` correction in an ok
episode (ADR-0006, ADR-0008). The paid run `server/eval-results/2026-11-24_1701_luna-low/` (graded
in `grading.md`, section 3) failed it on 5 entries in 4 episodes, and none of them moved a pick:

- three were a `spent` the story kept listing after a rest pick had made its member fresh, which
  the consequence clamp drops as `invented_liability` (ADR-0005's "fresh at once");
- one was Daoud's fired Strong Back taking the salt cake from Selma's hands: a beat's item had to
  be one its actor carries, and the prompt gives no form for a member handling another forward
  member's item;
- one was `halima-camel-tongue`, a forward member's real trait, given as a beat's target, where
  only an actor or a committed piece may stand.

The inventions that did move picks went uncounted: the full bucket of the run's grave swing, and a
barrier Amastan's cost invented at a camp's entrance. The coordinator of round 4 asked for the
three entries to be counted as what they are, and for a check on the uncounted inventions only
where a cheap, reliable one exists. The rules below are the agent's.

## Decision

- **A stale Spent is counted apart.** A `spent` listed after a kept rest made its member fresh is
  still dropped, now recorded as `stale_spent`, which gate 5 reports beside its repairs and does
  not count.
- **A fired cost may take another member's item.** A beat's item may be one another forward member
  carries when a cost of the actor's, other than Spent, fired in the same turn. An item nobody
  forward carries is still invented.
- **A liability named as a target is its member.** A beat's target that names a forward member's
  own trait, scar or held wound, whole or shortened, is replaced by that member as a
  `misplaced_id` when exactly one forward member holds it; otherwise it stays an invention.
- **The uncounted inventions:** the full bucket is now counted by ADR-0010's crossing check. A
  barrier invented at an entrance has no cheap, reliable check, since only the story tells it; it
  is left to the follow-up.

This narrows ADR-0006 (its id repairs gain the target) and ADR-0008 (its gate 5 loses the stale
Spent), and supersedes neither.

## Consequences

- On the 17:01 run's evidence, all five gated entries become a stale Spent, a legal beat or a
  repair, so gate 5 would have read 0 there. Rescoring an old run cannot show it: its corrections
  were recorded when it ran.
- **Worse:** the item check is structural. Any fired cost of the actor's admits any item a forward
  member carries in that turn, even one the cost has nothing to do with.
- **Worse:** a stale Spent that claimed to cross the forbids is no longer gated. The grave pick it
  licensed is still dropped, as `grave_without_cause`, and counted beside the gate.
- **Worse:** a trait named as a target is read as its member, though the model may have meant the
  weakness itself being acted on; either way the page shows that member.
- **Revisit** if `stale_spent` grows (the story keeps a rested member weary), or if cost-taken
  items show up where no cost could take things.

## Alternatives considered

- **A prompt form for handling another member's item.** The server floor is cheap and covers it;
  the prompt can follow if the owner wants the form spelled out.
- **Reporting the stale Spent under `liability_as_piece`.** It is not a piece credited to its
  member but a state the story kept too long; a kind of its own keeps the count readable.
- **Leaving the stale Spent gated.** Two runs' worth of such entries moved no pick, and the
  watch-over content that produced them is unchanged, so the gate would keep failing on story
  slips the server already repairs.
- **Clearing a liability named as a target instead of repairing it.** The target is a real id
  standing for one member; repairing it keeps the page's meaning, as the other misplaced ids do.
