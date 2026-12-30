---
id: ADR-0067
title: Words take their colour from the paper they lie on, through inherited variables
status: accepted
date: 2026-12-30
deciders: ["claude-code (AI)"]
context-repo: OdinMB/worlds-into-games
themes: [handover, accessibility]
---

# ADR-0067 · Words take their colour from the paper they lie on, through inherited variables

## Context

The book's styles gave each kind of word a colour of the palette directly: labels `--mid`, captions
`--umber`, status words `--terra`. All of them suit light paper. The poster look (ADR-0066) has dark pages,
coloured cards and light placards side by side, and the same label stands on all three.

## Decision

The shared styles name what a word is for: `--ink` for words, `--ink-soft` for labels, `--ink-note` for
captions and hints, `--ink-accent` for what stands out, and `--ring` for the dashes of the focus. The top of
`client/src/book/book.css` gives them today's colours once, for the whole book.

A look with papers of several colours sets all five once for each, on the paper itself, and whatever lies on
it inherits them. The same file paints the paper in that colour (`--ground`), so that what is measured is what
is shown. `client/src/looks/contrast.test.ts` asks for that, and holds each ink of the poster to 4.5 to 1 on
its ground and the ring to 3 to 1. The paper look is left as it is and not measured: its labels on the page have 3.6.

## Consequences

- A page added later, on papers there are, needs no colour of its own in the poster.
- **Worse:** a focus ring takes the colour for the paper around its button. One that lies on a neighbour's paper
  needs a line of its own in `grounds.css`, and no test finds it.
- **Worse:** a colour is no longer read off the rule that uses it, but off the paper around it.
- **Worse:** `color` is inherited as a finished colour, so each ground must also say `color:var(--ink)`, and
  one that forgets keeps the ink of the paper around it. The test asks for it.
- **Worse:** the test knows which colours lie on a ground, not which element lies where. A paper painted
  outside `grounds.css`, a picture or a fade behind words, is measured by nobody.
- Revisit if a look needs a kind of word that none of the five names fits.

## Alternatives considered

- **Another colour for each label on each paper, in the look's own styles:** a long list, since labels and
  names stand on page, card and placard, and a new page would be unreadable until someone notices.
- **Blend modes, or a light copy of the page's words:** nobody could say, or test, what contrast comes out.
