---
id: ADR-0027
title: The book turns a page per spread, not per hash; choosing a crew member redraws the Crew spread's right page in place
status: accepted
date: 2026-11-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [accessibility]
---

# ADR-0027 · The book turns a page per spread, not per hash; choosing a crew member redraws the Crew spread's right page in place

## Context

The owner asked for the crew overview and the five crew member spreads to become one Crew spread
(`.plans/completed/2026-11-28_crew-spread-and-one-custom.md`; `concept/decisions.md`, "Book structure, the
Crew spread and the reference pages"): the camp and the walking crew lined up on the left page,
and on the right the details of the member chosen on the left, which change when another figure
is chosen. Each member's details had their own address, `#crew-<id>`, which the owner wanted kept.

`PageTurn` (`client/src/book/PageTurn.tsx`) starts a leaf turn whenever its frame key changes and
redraws in place when only its value changes. Until then every hash was its own frame key
(`App.tsx` passed `toHash(route)` and read the route back from the key), so moving from
`#crew-a` to `#crew-b` would turn a leaf that landed on an identical left page. `PageTurn` also
resets its state whenever its value changes identity, so a value rebuilt on every render would
redraw without end.

## Decision

The frame key is the spread's key, not the route's hash: `spreadKey(route)` in
`client/src/book/route.ts` gives `#crew` for every crew route and the hash for every other
route. The frame's value is `{ book, route }`, kept as the same object while neither the book
nor the route's hash changes (`useSpread` in `App.tsx`), and `render` and `forward` read the route
from the frame's value; the helper that parsed a route back out of a frame key is gone. The open
book's part of `App` is its own `ShownBook` component, so that hook sits after `App`'s early
returns. The Crew spread's pages keep the keys `#crew:l` and `#crew:r`, so the left page stays
mounted from member to member and focus stays on the figure chosen (`aria-current="true"`), and
`Spreads.tsx` keys `CrewRight` by the member's id, so a picker open for one member closes on the
next. `#crew` parses to a crew ask with no member, and `resolve` opens the first walking member in
camp-line order, rewriting the URL to `#crew-<id>`.

The plan that Odin Mühlenbein approved on 2026-11-28 stated this choice; the code carries it
out.

## Consequences

- Moving between crew members is instant and keeps the reader's place: no leaf turns, the left
  page and its focus stay, and each member stays addressable by hash and in the browser's
  history.
- A turn's outgoing frame keeps its own route in its value, so it draws itself as it was, as
  before.
- The book's order ranks every crew route at one place, so `rank` and `direction` no longer need
  the walking crew.
- **Worse:** a frame key no longer names the route, so anything that needs the route must read
  the frame's value; and the value's identity is now load-bearing (an object rebuilt each render
  would loop `PageTurn`), which only `useSpread` guards, with no test, since jsdom does not run the
  turn.
- **Worse:** the Crew tab always opens the first walking member; the last member viewed is not
  remembered.
- Revisit if another spread gains sub-pages that should redraw in place (`spreadKey` is where
  they would group), or if a spread's left and right pages ever need to turn independently.

## Alternatives considered

- **A leaf turn per member, as before.** Redraws an unchanged left page with a full turn, and
  goes against the owner's "selecting a figure changes the right page".
- **The selected member as component state, with `#crew` the only address.** No routing change,
  but the member is no longer addressable or in the browser's history, which the owner wanted
  kept.
- **`useMemo` on the book and the route's hash.** The plan's wording; the React hooks lint rules
  flag a memo that reads the route without listing it, so the same identity is kept with the
  state-from-previous-render pattern instead.
