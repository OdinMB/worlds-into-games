---
id: ADR-0061
title: The client asks for a picture by what it shows and always gets one, the world's or a drawn stand-in
status: accepted
date: 2026-12-29
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [handover]
---

# ADR-0061 · The client asks for a picture by what it shows and always gets one, the world's or a drawn stand-in

## Context

Every picture was listed by hand in `client/src/art.ts`, and each of the 20 places that show one handled
a missing one in its own way: a blank, a cloth bundle, the desert camp, or no badge at all, so that a
gift without a picture could not be opened. A world without pictures showed camels, a Moorish arch and
empty portraits. Worlds are now folders that others make (ADR-0059), and most will begin with no
pictures.

## Decision

- A page names what a picture shows, a kind and an id (`<Picture of={{ kind: 'crew', id }} />`), and
  never an address. `client/src/world/pictures.ts` finds the file in the world's `pictures/` by its
  name, WebP before PNG before SVG. There is no list to keep.
- Where the world has no file, `Picture` draws a stand-in for that kind of thing: an inline cut-paper
  drawing in the palette's colours that would suit any world. So every page can count on a picture, and
  every gift can be opened.
- The engine keeps no picture of its own that belongs to one world. The road's tent, fire and city are
  files of Salt Caravan like the rest.
- A beat shows the first of these: the item held close up, a picture it lists, its actor, the challenge,
  each only if there is a file; then the actor's stand-in, or the challenge's.

## Consequences

- A world is playable and looks whole before it has a single picture, and pictures can come one by one.
- A stand-in takes on a world's own colours, since it is drawn with their names.
- **Worse:** a file with a mistaken name is not an error; its stand-in shows instead. The world's tools
  have to point it out.
- **Worse:** a picture is found by the id of the piece it belongs to. Only a beat follows a `picture.id`
  of the texts, so one that names another piece shows that piece there and has no effect elsewhere.
- **Worse:** a picture may be an `img` or an `svg`, and each style rule that places one by its element
  has to name both.
- **Worse:** every player loads the drawings, less than 25 kB of the game's script before compression,
  also in a world that has every picture.
- Revisit if two worlds want different stand-ins.

## Alternatives considered

- **The tables of addresses, with gaps filled by SVG files:** fewer callers change, but such pictures
  cannot follow a world's colours, and each caller goes on handling what is missing.
- **Salt Caravan's pictures as the fallback:** nothing to draw, but every other world would show camels.
