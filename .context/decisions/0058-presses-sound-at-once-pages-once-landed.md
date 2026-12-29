---
id: ADR-0058
title: What the player does sounds where it happens; what comes to lie open sounds once its page has landed
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: []
---

# ADR-0058 · What the player does sounds where it happens; what comes to lie open sounds once its page has landed

## Context

Some sounds answer a press: a choice made, a crew member chosen, setting out. Others belong to something
the player comes to see: a new encounter, a step's gain or loss. A page of the book is drawn up to three
times while a leaf turns (still, on the leaf's faces, then live) and again on every return, and the
reader's state (ADR-0041) runs up to 0.9 seconds ahead of the page one sees.

## Decision

Presses and the server's answers call the player directly, in the code that handles them.

What is seen is found out in one place. `PageTurn` reports each turn that starts and each spread that
lies open once no turn is under way, and knows nothing of sound. A pure function
(`client/src/audio/moments.ts`) compares each such spread with what was heard before and names the effect,
if it is new: an encounter once per threshold, a consequence once per telling. Two tellings are told
apart as the reader does it (`client/src/episode/liveTelling.ts`), so a second Set out at the same
threshold sounds again.

Re-reading is silent but for the turning pages. A threshold whose telling was lost makes no more sounds.

## Consequences

- A sound comes with what it belongs to, never ahead of the page, and a card one leafs past before it has
  landed stays silent until one goes back to it.
- The rules on when something sounds are tested without a browser.
- **Worse:** a new sound asks which of the two ways it belongs to, and the direct calls are spread over
  the pickers, the crew pick and `App.tsx`.
- **Worse:** what was heard is forgotten on a reload, so a consequence read again may sound once more.
- Revisit if sounds are ever tied to a single beat: `moments.ts` sees spreads, not beats.

## Alternatives considered

- **A card that sounds when it is drawn:** sounds up to three times, and on every return.
- **Deriving from the spread asked for:** sounds up to 0.9 seconds before it is seen.
- **Deriving everything from state:** a press on a choice already made changes no state.
- **The live region's record of what was said:** it counts a part as said before its page has landed.
