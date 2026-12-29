---
id: ADR-0032
title: Every road draws at least one resting place that offers a tend; a draw without one is drawn again
status: accepted
date: 2026-11-28
deciders: ["Odin Mühlenbein"]
context-repo: worlds-into-games
---

# ADR-0032 · Every road draws at least one resting place that offers a tend; a draw without one is drawn again

## Context

ADR-0030 put resting places on the road as fixed content: before thresholds 3 and 6 of the
8-road, `run/roll.py` drew two distinct places from the library, uniformly, from the seed's
`rests` stream. Since the resting places replaced the night's Tend (ADR-0030), a wound stays until
a resting place's tend closes it into a scar; nothing else on the road treats one. Two of the six DRAFT places, the Homeward Caravan and the
Roofless Waystation, offered no tend action, so about one road in fifteen drew a pair that could
heal no wound at all. The resting places build put this to the owner for his read.

On 2026-11-28 the owner chose, among the options put to him, that a run never draws the two
places that offer no tend together ("option 2"). The same day he approved filling the library's
gaps in what places teach and trade; that content change gave no place a new tend. No person's
data is involved: places, draws and seeds are fixed game content and the run's own randomness.

## Decision

At least one of a road's resting places offers a tend, meaning one of its actions has a `tend`
effect, as the content says; the roll names no place ids. `run/roll.py` draws the places as before,
a `sample` of the sorted library from the seed's `rests` stream, and draws again from the same
stream until the draw holds a place that offers a tend. Every draw that holds one is then equally
likely, and a seed whose first draw already held one keeps its places. Rolling a run is refused
(`ValueError`) when the road has resting places and no place in the library offers a tend. This
narrows ADR-0030's uniform draw and leaves the rest of ADR-0030 as it is.

## Consequences

- Every road reaches a place that can treat a wound; the "one run in fifteen" of ADR-0030's
  consequences no longer happens. The player still chooses: a visit's three actions may pass the
  tend by, and a crew can still reach the end wounded.
- The places no longer come up equally often. With the shipped six, each place without a tend is
  on 4 of the 14 allowed pairs (about 29% of roads, from 33%), and each place with one on 5 of 14
  (about 36%). The more places lack a tend, the larger this bias, and the more redraws a roll takes.
- The library must keep at least one place that offers a tend: a content test holds it for the
  shipped setting, and a setting without one cannot roll a run with resting places.
- Seeds that drew the two tendless places now draw other places. Saved runs keep the road they
  rolled, so nothing saved changes.
- Revisit when a road holds more resting places (a longer road, or the forks ADR-0030 names), when
  a tend becomes conditional, or when the draw needs another rule of the same kind (some place that
  teaches, some that trades): several such rules would want one check over the whole draw rather
  than one redraw loop per rule.

## Alternatives considered

- **A tend at every place** — every road could heal, but every place would also become a healer,
  and the two places without one would lose what sets them apart.
- **Leaving the uniform draw** — about one road in fifteen could heal no wound once a wound was
  taken.
- **Naming the forbidden pair** — breaks silently the day a place is added, removed or rewritten.
- **Choosing uniformly among every allowed draw, listed up front** — as fair as the redraw, but it
  moves every seed's places and the list grows with the library and the number of rests.
- **Drawing a tending place first, then the others** — never needs a second draw, but it is not
  uniform over the allowed draws: it favours pairs of two places that tend.
