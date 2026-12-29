---
id: ADR-0029
title: Spent, rest and the night's four consequence effects retire from content, arbiter and run; four effects remain
status: accepted
date: 2026-11-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
supersedes: ["ADR-0011", "ADR-0023"]
themes: [ai-risk]
---

# ADR-0029 · Spent, rest and the night's four consequence effects retire from content, arbiter and run; four effects remain

## Context

On 2026-11-28 the owner dropped the night's camp work ("Resting places replace the night" in
`concept/decisions.md`): no watch jobs, no Learn more, no Tend and no asking before an encounter,
no weary or Spent status, and resting places after thresholds 3 and 6 as the only source of recon,
healing and new rites and customs. The plan `.plans/resting-places.md` builds it in two phases;
this entry is the first.

Two mechanisms rested on the night. A member who worked a camp job was weary, and one sent
forward anyway arrived Spent: a liability source `spent` the arbiter could fire, a `rest` effect
that ended it, and a `stale_spent` correction for a `spent` the story kept after a rest, counted
apart from gate 5 (ADR-0011). And four effects landed on the next night rather than in the
encounter (ADR-0023): `scout`, `tend-waived`, `camp-job-gained` and `camp-job-lost`. The shipped
content held 34 entries with these five effects across the eight challenges, and the test
fixtures 9; many were an asks variant's only good, and six were the price of an ask still unmet
at the end. The paid bake-off had measured the arbiter's prompt with Spent in it. No person's data
is involved: the content and the prompt carry fixed game text only.

## Decision

The closed effect table keeps four effects: `item-gained`, `item-lost`, `wound` and `lost`.
Spent leaves the arbiter whole (the roster's `weary`, a member's `weary` and `spent`, the `spent`
liability source and its piece credit, the `rest` effect's target rule and once-per-encounter
bookkeeping, the `stale_spent` correction kind, and Spent's exception to handling another member's
item) and leaves the prompt and its worked example, so `PROMPT_VERSION` moves. Each retired entry
is rewritten onto a remaining effect, not deleted: a good becomes `item-gained`, naming an item
from `items.yaml` that fits its story; a `camp-job-lost` becomes `item-lost` where its story is
gear lost or spoiled, otherwise a `wound` with a generic card, which all six unmet-ask prices
became, so a crew that carries nothing still pays them. Entry ids stay where the meaning survives.
After every threshold the run opens a plain `Night`; its `job_change` and `waivers` stay 0 until
the second phase deletes the night.

Carried on unchanged from the entries this supersedes: a beat's item may be one another forward
member carries when a cost of the actor's fired in the same turn (now any cost, since Spent is
gone), and a forward member's own trait, scar or held wound named as a beat's target is read as
that member (ADR-0011); `run/aftermath.py`'s `apply_resolution` is the run's one place where every
effect lands, its exhaustive match failing the type check for a new effect, and the night before a
threshold moves into its record there (ADR-0023).

This narrows ADR-0005 (five rows leave its effect table, and the stale-Spent and second-rest drops
leave its server rules), ADR-0006 (`spent` named as a piece and the prompt's Spent rule go) and
ADR-0013 (the rest guardrail and `stale_spent` leave its list, and the fake arbiter no longer
fires Spent), and supersedes none of them.

The owner made the decision to retire the night and chose, in session, to rewrite its entries onto
items and wounds; the four remaining effects and the rewrite rules are the agent's, confirmed with
the plan.

## Consequences

- Every encounter's list now gains or loses items, wounds or loses members; goods are items only,
  so the spares grow over a road until resting places give them a use in the second phase.
- The eval cases follow: the `weary` lines are gone, `why` texts no longer narrate Spent or camp
  jobs, one case is renamed (`lender-of-shade-rag-rumour-spent-sleeper` became `…-no-sleeper`), and
  one anchor (`empty-waystation-meal-refused`) widens, since the meal's own good no longer waits for
  a Spent walker.
- **Worse:** the bake-off measured the prompt with Spent. Until the owner's targeted luna-low run
  on the cases this touched, the arbiter's judging of the rewritten entries is unmeasured.
- **Worse:** an unmet-ask price that is now a wound counts toward the wound caps and cannot fall on
  a member who holds its card, so the server can drop it where a lost camp job always landed.
- **Worse:** run folders from before this change rescore against the changed content and cases
  with only a warning, so their scores do not compare with a new run's; saved runs load with the
  content-hash warning.
- **Revisit** if the harness shows spares piling up across a road, or the luna-low check shows the
  rewritten entries judged unlike the entries they replace.

## Alternatives considered

- **Carrying the night's effects to the next resting place** (an action more or fewer, an action's
  item waived). After threshold 6 there is no resting place ahead, so such an entry would be a
  silent no-op the arbiter could still pick.
- **A new `tended` good effect**, a wound healed by an encounter: new design nobody asked for.
- **Deleting the retired entries.** Many asks variants would lose their only good, and six asks
  their price for staying unmet.
- **Keeping Spent without camp work.** Nothing would make a member weary, so every Spent rule would
  be dead code the prompt still described.
