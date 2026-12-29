---
id: ADR-0041
title: The reader's place is client state held above the page turn, and a step's extra spreads are leaves of one route
status: accepted
date: 2026-11-30
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [accessibility]
---

# ADR-0041 · The reader's place is client state held above the page turn, and a step's extra spreads are leaves of one route

## Context

On 2026-11-29 the owner asked that an encounter's story beats appear one at a time, on a tap on a
phone and on a click, Space or Enter on a desktop, each where it belongs on its page
(`.plans/completed/2026-11-30_tap-to-reveal-beats.md`). Until then a step's beats appeared the moment the
server streamed them, all into the left page's column, which spaced them evenly, so every new beat
moved the ones above it, and past about three beats the column scrolled. On a phone held sideways
(844x390, a 722px book) the left page holds about two beats, so most steps scrolled there.

Gating the beats needs state the client did not have: how far into the telling the reader has
read, a tap made before the next beat arrived, and, once a step is too long for one spread, which
of its spreads is open. The spreads were routes: each step had its hash (`#step-2`), and
`PageTurn` (`client/src/book/PageTurn.tsx`) turned a leaf whenever its frame key changed and
redrew in place when only its value changed, with each frame drawing its pages from its own value
(ADR-0027). `useRun` held the server's state (the run and the telling's playback). How many
spreads a step takes depends on the measured layout (ADR-0042), so it differs between a desktop
and a phone. No person's data is involved: the beats are fixed content and the arbiter's prose.

## Decision

The reader's place is client state held above the page turn. A pure reducer,
`client/src/episode/reveal.ts`, reads a telling as one sequence of parts (each step's beats, then
its ending, the consequence or the quiet slip) and keeps how many parts are read, one remembered
tap, and the leaf open on each step; it says what a tap does next (show the next part, turn to a
later leaf with its first beat, turn to the next step or the told page as Read on would, remember
the tap, or nothing). One hook, `client/src/episode/useReader.ts`, called in `ShownBook`
(`client/src/App.tsx`), holds the live telling's reader, each re-read crossing's leaves and the
pages' measures (`client/src/episode/measures.ts`), keyed by episode (`live`, or
`past-<crossing>`); it opens a step as the book turns to it (Read on, a tap, its address and a
reload all pass the same way, checked during render), lets a remembered tap show what arrives,
navigates where a tap turns the page, and gives the live region its words
(`client/src/episode/announce.ts`). The keys and clicks that go on are listened for by `useGoOn`
(`client/src/episode/advanceInput.ts`). A re-reading is the same reader with everything read, so
only its leaves move.

The hook's snapshot of the step on show (`ReaderView`) joins `PageTurn`'s frame value, so a reveal
redraws in place and a turning frame draws its beats as they were. A step's extra spreads are
leaves of its one route: the frame key is the spread's key plus `·<leaf>` from leaf 2 on, a higher
leaf turns forward and a lower one (*Earlier*) back, and the hash never names a leaf. Pages get the
snapshot and the hook's callbacks through `spreadPages`, live and re-read alike.

The plan that Odin Mühlenbein approved on 2026-11-30 stated this choice; the code carries it out.

## Consequences

- The reader sets the pace and the story no longer jumps as it arrives; a page turn, a re-reading
  and a reload all show what the reader has read, and nothing unread is in the accessibility tree.
- The server, the stream and the hidden-threshold rules (ADR-0021, ADR-0036) are untouched: gating
  is presentation only.
- A frame's value now carries the snapshot, so its identity is load-bearing in one more way: the
  hook keeps the snapshot as the same object while nothing in it changes (`sameView`, tested), and
  `useSpread` compares it (untested, since jsdom runs no page turn and the client has no React
  testing library).
- **Worse:** a leaf has no address. A reload or a link opens a long step on its first leaf, and the
  browser's Back steps over a step's leaves.
- **Worse:** the reader is lost on a reload; a reload mid-telling shows the steps before the open
  one whole and the open step from its first beat, as the owner chose, and a re-reading's leaves
  restart.
- **Worse:** the hook gathers every render-time change (a new telling, a step opened, a remembered
  tap answered, the snapshot, the live region's words) into one state update; the pure parts live
  in their own modules, but the order of those changes is the hook's alone and untested.
- **Worse:** the reader is threaded through `spreadPages` to the step pages, live and re-read, though
  only they use it.
- Revisit if a leaf ever needs an address (a shared link into a long step), if a setting to show
  beats without tapping is added (the plan's follow-up), or if the reader's place must survive a
  reload (it would then belong in storage or on the server).

## Alternatives considered

- **The leaf in the hash** (`#step-2-2`). `route.ts` would need the DOM to know how many leaves a
  step has, and an address from a desktop would name a leaf a phone does not have.
- **The reveal state in `useRun`, beside the playback.** `useRun` holds the server's state, and the
  leaves need the pages' measures, which are the book's.
- **A React context instead of the frame value.** The outgoing frame of a turn would draw the new
  state, so a revealed beat or the next leaf would show on the page being turned away.
