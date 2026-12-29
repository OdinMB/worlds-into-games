---
id: ADR-0045
title: The step pages get the reader from a context that each page-turn frame provides with its own snapshot
status: accepted
date: 2026-11-30
deciders: ["claude-code (AI)"]
context-repo: OdinMB/worlds-into-games
themes: [maintainability]
---

# ADR-0045 · The step pages get the reader from a context that each page-turn frame provides with its own snapshot

## Context

ADR-0041 put the reader's place in one hook above the page turn and had its snapshot of the step on
show (`ReaderView`) travel in `PageTurn`'s frame value, so a turning frame draws its beats as they
were. It handed the reader to the step pages through `spreadPages`, live and re-read alike, though
only the step pages use it, and listed that threading as a downside. It rejected "a React context
instead of the frame value" because one context above the page turn would give the outgoing frame
the new state, so a revealed beat or the next leaf would show on the page being turned away.

The client tidy-up of 2026-11-30 (`.plans/2026-11-28_build-followup.md`, batch 2) asked for the
reader to stop passing through the router. No person's data is involved.

## Decision

The step pages read the reader with `useReading()` from `client/src/episode/readerContext.ts`.
The provider is not above the page turn: `ShownBook` (`client/src/App.tsx`) wraps each frame's
pages in `ReaderContext.Provider` inside `PageTurn`'s `render(frame)`, with the hook's callbacks
and that frame's own snapshot (`{ ...reading, view: frame.value.view }`). The snapshot still
travels in the frame value as ADR-0041 decided, so an outgoing frame keeps drawing its beats as
they were. `spreadPages`, `book/Spreads.tsx` and `PastSpread` no longer take the reader.

This narrows ADR-0041 on how the reader reaches the pages; its reader state, its snapshot in the
frame value and its leaves of one route hold as written. Its rejection of a context stands for a
single provider above the page turn, which this is not. It does not supersede it.

## Consequences

- The router and the re-read spread carry nothing they do not use; only the two step pages read
  the reader.
- A step page drawn outside a frame throws (`useReading`), so a page added to another route that
  starts reading the reader fails loudly rather than drawing nothing.
- Two of ADR-0041's downsides no longer hold: the hook's order of render-time changes is now the
  pure `gathered()` in `useReader.ts`, unit-tested, and the client has a React testing library
  (`@testing-library/react` with jsdom, opt-in per test file, `.context/development.md`).
- **Worse:** the provider's value is a new object on every render, so every step page reading it
  redraws whenever `ShownBook` does; they redrew on each render before too, through their props.
- **Worse:** whether a page gets the reader now depends on where it is drawn rather than on its
  props, which a reader of `spreadPages` alone no longer sees.

## Alternatives considered

- **Keep threading the reader through `spreadPages`.** It works, but every route's builder passes
  a value only two pages use.
- **One provider above `PageTurn`.** Rejected in ADR-0041 for the reason it gave: the outgoing
  frame would draw the new state.
