---
id: ADR-0056
title: The site is four HTML entries of one Vite build, and only the game's entry loads React
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [accessibility]
---

# ADR-0056 · The site is four HTML entries of one Vite build, and only the game's entry loads React

## Context

The site opened straight into the game. The owner decided on an overview page before it, a legal notice
and a privacy page. A visitor who has not decided to play should not wait for the game's code, and the
legal pages must say who runs the site even where a script fails. The game keeps its place in the
address's hash, and the static host serves files, with rewrites for the addresses it has no file for.

## Decision

One Vite build has four entries, each an HTML file of its own: the overview at `/`, the legal notice at
`/imprint/`, the privacy page at `/privacy/` and the game at `/play/`. The three pages before the game
are written out in HTML, with small TypeScript modules (`client/src/site/`) and a look of their own;
only `/play/` loads React. The game's hash routes stay as they were, under the new path.

`render.yaml` rewrites each address, with and without its last slash, to its page. There is no rule that
catches everything, so an unknown address is a 404. A returning player lands on the overview as everyone
does, and its play buttons say *Back to your caravan*.

## Consequences

- The overview loads about 3 kB of scripts, and its words are there without any.
- A module the overview shares with the game must not import React: `api/awake.ts` lost its hook to
  `api/useServer.ts` for this.
- **Worse:** footer and page heads are written three times. A shared one would need a build plugin; the
  tests hold the links and the credit in all three.
- **Worse:** a new page needs its entry in `vite.config.ts` and two rewrites. A test fails without the
  rewrites.
- **Worse:** an address of the game shared before this change opens the overview.
- Revisit when a fifth page comes, or when the pages need content that changes between builds.

## Alternatives considered

- **React for the three pages too:** ships React for three example tabs, and the legal pages would be
  blank without JavaScript.
- **One app that switches on the path:** ties the overview to the game's bundle.
- **A returning player sent straight to the game:** makes the overview unreachable for them.
