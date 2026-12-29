---
id: ADR-0015
title: A real id in the wrong form, field or hands is misplaced, not invented; a beat naming a thing the scene lacks is dropped
status: accepted
date: 2026-11-25
deciders: ["claude-code (AI)"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0015 · A real id in the wrong form, field or hands is misplaced, not invented; a beat naming a thing the scene lacks is dropped

## Context

Gate 5 counts the episodes holding an `invented_reference` or `invented_liability` correction
and tolerates them in at most 2% of ok episodes, none of whose drop changed a gain or loss
(ADR-0014, after the owner's "Invented details tolerated"). Real ids the server can repair or
read correctly were already counted apart as `misplaced_id` (ADR-0006, ADR-0011).

The paid run `server/eval-results/2026-11-24_2328_luna-low/` failed gate 5 at 6 of 203 ok
episodes (3.0%). Its grading (`grading.md`, section 2), checked by a second reader, found that
none of the 8 corrections in those episodes named a thing absent from the scene: the committed
rite by its picture's id (`rite.ask-leave-aloud`), a member's id joined to the item he carries
(`daoud-iron-spade`), a committed custom acting a beat (`no-strangers-salt`), a carried item put in
the challenge's `item` field when the challenge takes it (two episodes), and a real item in the
hands of a member who does not carry it (`palm-rope`). In all six the raw and enforced picks
matched. The same grading found the inventions that do matter uncounted: in three episodes Daoud
lays "his knife", which nothing forward carries, in a beat's action and prose with `item: null`,
so the items-carried check, which reads only the `item` field, never saw it. The run's
coordinator asked for the six slips to be reclassified, still dropped and shown as before, and
for that gap to be closed.

The owner's decision "A narrative rogue, not a rules engine" keeps code guardrails in the game for
what must never happen, people or items not in the scene among them, each stated in the arbiter's
instructions; a guardrail bounds outcomes and never decides one.

## Decision

**Misplaced, not invented.** The server drops or clears these as before, but records them as
`misplaced_id`, which gate 5 does not count:

- a committed piece named in the wrong form (`arbiter.near_ids.misplaced_piece`): by its
  picture's id (`rite.<id>`, `custom.<id>`, `item.<id>`, a forward member's portrait), or as a
  forward member's id joined to an item that member carries, wherever a piece is assessed, acted
  or lit, and as a beat's target or close-up;
- a committed piece (the rite, a custom, a carried item), or one in the wrong form, acting a beat,
  which it does only through `crew`;
- a carried item as a beat's item in hands that may not use it: another forward member's, or the
  challenge's.

These stay inventions: a member's id joined to another member's item, an item nobody forward
carries, an uncommitted rite or custom, a back-row member, and every drop in a field the outcome
reads (an item spent on the ask, a fired cost), so that a drop that could move a gain or loss is
always judged for it.

**A thing the scene lacks, named in a beat's action, is invented** (`arbiter.held_things`). A beat
acted by a forward member or `crew` whose action calls "his", "her" or "their" a carried thing
(within three words, before a word such as "of" or "the" that starts another phrase), where no item
a forward member carries, nor one an entry on the list gives, has that word in its name, is
dropped as `invented_reference`. The words are a closed list in the module: the shipped items' own
nouns and the hand tools and blades no item is. Whose hands the thing is in is left to the `item`
field's check. The action alone is read, not the line, a fired cost or a pick, so the drop is story
and never changes a gain or loss. The prompt states the rule once, beside the beat item rule.

This narrows ADR-0011's and ADR-0014's gate 5 and supersedes neither.

## Consequences

- Run 2328, re-enforced under this server from its stored raw episodes
  (`server/eval-results/2026-11-24_2328_luna-low-rescored/`): gate 5 passes at 3 of 203 ok
  episodes (1.5%), the three knife beats, none moving a gain or loss; the six reclassified episodes
  hold 18 `misplaced_id` corrections; no pick changed and no episode was rejected.
- The knife inventions behind the grading's worry about invented means are now counted, and a
  player no longer sees a member lay a blade he does not carry.
- **Worse:** a real item in the wrong member's hands, which breaks the prompt's item rule, no
  longer counts toward gate 5; only the `misplaced_id` figure shows it. If it clusters, the
  rule's wording, not the gate, is the lever.
- **Worse:** the held-things check is a word list over prose. It misses a thing named without a
  possessive ("lays a knife"), named in the line, or worded off the list, and it can drop a fair
  beat whose possessive means someone else, or whose thing the place owns. A beat it drops can
  leave a turn without beats, which rejects the episode, as an invented actor always could. The
  rescore found no such case in 203 episodes.
- **Worse:** the iron spade's name holds no "blade", so "his blade" with only the spade carried is
  dropped; this follows the evals' reading that the spade is no drawn blade (ADR-0013).
- **Worse:** a fired cost whose reason names an uncarried knife still stands, and a crossing it
  claims still licenses a grave; only the evals' crossing measure counts it (ADR-0013).
- **Revisit** if the misplaced figure grows run over run, if a held-things drop rejects an
  episode or removes a fair beat in a paid run, or if the content gains items whose names the
  list lacks.

## Alternatives considered

- **Folding the misplaced ids to the real one** (crediting `rite.ask-leave-aloud` to the rite,
  making a custom's beat `crew`'s), as the grading proposed. It changes what the player sees; the
  coordinator asked for the handling to stay as it was, with only the count changing.
- **Treating `<member>-<item>` with another member's id as misplaced too.** It is a guess at which
  of two real things was meant; the grading listed it as a negative case.
- **Reclassifying drops in spent_on_ask and fired costs.** Those fields move outcomes, and a
  misplaced kind is never judged for its effect.
- **Counting prose things only in the evals**, as the grading's appendix suggested. It would
  measure the knife but still show it to the player; the owner's guardrail list names items not in
  the scene.
- **Requiring the arbiter to set `item` for any thing a beat uses.** A prompt rule only; the server
  could not tell when it was broken.
