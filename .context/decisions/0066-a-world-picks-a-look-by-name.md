---
id: ADR-0066
title: A look of the book ships with the client, a world picks it by name, and a build holds only that one
status: accepted
date: 2026-12-30
deciders: ["claude-code (AI)"]
context-repo: OdinMB/worlds-into-games
themes: [handover]
---

# ADR-0066 · A look of the book ships with the client, a world picks it by name, and a build holds only that one

## Context

The second world, a bank heist, played in Salt Caravan's paper book with other colours: torn edges, old type,
a toy theatre with curtains. On 2026-12-30 the owner chose another look for it from three rendered pages, a
film poster at night. A world could set ten colours and nothing else, and an author of a world is promised
to need no code (`README.md`).

The book's styles are some 1,650 lines of plain global CSS: the prototype's, and a file for each spread
beside its component (ADR-0024, ADR-0035). Their class names are checked by nothing and promised to nobody.
Each game is a build of its own that holds one world (ADR-0065).

## Decision

A look ships with the client as a folder of `client/src/looks/`, and a world picks one with `look:` in its
`book.yaml`: `paper`, today's book and the default, or `poster`. The build takes in that folder alone, as
`@look`, after every other style. No look names a world, and any world may pick any.

What the code knows of a look stands in five places, each a lookup by the look's name and never a question
"is it the poster?":

- `content/book.py`: the names there are, and the colours a look brings. They reach the client under the
  world's own.
- `world_kit/prompts.py`: how pictures are to be made for a world that doesn't say.
- `client/world/head.ts`: which colour the browser's bar has.
- `client/world/plugin.ts`: which looks mix their shades of paper from a world's own colours.
- Its folder: fonts, outlines and styles, exported by its `index.ts`.

A look's styles for all spreads stand together in that folder and not beside each component, unlike ADR-0035,
which holds for the shared styles. They change with the look, and a build must be able to leave them out.

A look changes paint: colour, shape, shadow, light, type. Sizes and paddings carry measured fits and stay the
shared styles', but for the few that the head of the look's `spreads.css` names. Faces are set no wider than those they replace, because the pages count characters to a line.

## Consequences

- An author writes one word, and a world's own colours still win over the look's.
- Salt Caravan's build holds nothing of the poster, its fonts included, and the other way round.
- **Worse:** a spread's look now stands in two folders. Whoever changes a component's markup or class names
  must look in each folder of `looks/` too, and only the browser shows what was missed.
- **Worse:** a look's rules win by coming last, so one that sets a size also beats the small screens' rules.
  That it doesn't is a convention, held by review.
- **Worse:** changing `look:` restarts the dev server.
- **Worse:** an author who wants a third look needs code.
- Revisit when a third look is wanted: the facts outside the folder could then move into one file per look.

## Alternatives considered

- **A stylesheet and fonts in the world's folder:** the heist's look would stay out of the shared code, and an
  author could draw their own. But a world would be tied to class names nobody promises to keep, so a later
  change to the book would break other people's worlds without an error.
- **More settings in `book.yaml`** (fonts, shadows, edges): beams, a doorway and a bare stage are shapes, not
  values, so settings can't draw the poster.
- **Both looks in every build, switched by an attribute:** no alias and no restart, but each game would carry
  the other's rules and every one of them a prefix.
