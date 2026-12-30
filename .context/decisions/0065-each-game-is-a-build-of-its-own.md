---
id: ADR-0065
title: Each game is a build of its own, and only a build without SETTING is the owner's site
status: accepted
date: 2026-12-30
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [handover]
---

# ADR-0065 · Each game is a build of its own, and only a build without SETTING is the owner's site

Replaces three parts of earlier decisions. Of ADR-0056: that one Vite build has all of the site's pages; the
first game's build has the four it describes, and each further game is a build of its own. Of ADR-0060: that
`SETTING` alone chooses the client's world; without it, `worlds/site.json` does. Of ADR-0048: that a browser
remembers one run; it remembers one for each game. The rest of all three stands.

## Context

The site is to have two games (ADR-0064), and a client build holds one world: its texts, pictures, sounds
and colours come in as `@world`. Whoever builds a world of their own must not publish the owner's overview,
legal notice, privacy page, host name or visit count with it, not even by forgetting to take them out. That
also holds for someone who hosts Salt Caravan or the heist just as they come.

## Decision

`client/world/site.ts` says which build is asked for, from the environment alone.

- **Without `SETTING`, the owner's site.** `client/build.mjs` runs one Vite build per game in
  `worlds/site.json`, each a process of its own. The first writes the overview, the legal pages and its game
  at `/play/`. Each further one writes its game into the folder of its address, everything it loads
  included.
- **With `SETTING`, that world's game alone,** whichever world it is: at `/play/`, with a first page that
  leads there, and one link, to the source code.
- Only a game of the site links the legal pages, counts visits, and has the site's name and host in its
  link preview. A game alone has its own title there, and the `host` its `book.yaml` gives, if any. The
  site's host stands in `site.ts` and in no world.
- Each game keeps its run in the browser under its world's name (`salt-caravan.run`). The reading pace and
  the sound settings are the same entries in every game.

## Consequences

- A game cannot show another's words, pictures or sounds, since its build never reads them.
- Building one's own world needs one variable, set for the server and for the client's build, and nothing
  has to be taken out.
- **Worse:** a game alone has no legal notice and no privacy page. Whoever hosts it adds what they need.
- **Worse:** who plays both games downloads the engine and its fonts twice.
- **Worse:** `npm run dev` shows one game at a time. At another game's address it says how to start that
  one; the whole site can be seen only after a build.
- **Worse:** a build that forgets `SETTING` is the owner's site, legal pages included. The README says so.
- **Worse:** the site's build takes a few seconds more for each game, and has a script of its own.
- Revisit if the games become many, or if their shared code grows so large that loading it twice is felt.

## Alternatives considered

- **One build in which each page picks its world:** both games under `npm run dev` and no build script, but
  each game would carry the other's texts, or every module that reads the world would have to wait for it,
  and only tests would keep the worlds apart.
- **A constant that names the site's world, whose build alone has the legal pages** (the rejected stub
  ADR-0062): someone who hosts that world as it comes would show the owner's legal pages.
- **A mark in the world's `book.yaml`:** a copied world would carry it along.
