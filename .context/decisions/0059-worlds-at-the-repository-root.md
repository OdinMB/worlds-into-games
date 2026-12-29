---
id: ADR-0059
title: Worlds live in worlds/ at the repository root, and both Render services build from the root
status: accepted
date: 2026-12-29
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [handover]
---

# ADR-0059 · Worlds live in worlds/ at the repository root, and both Render services build from the root

## Context

A world was a folder of texts inside the server's Python package,
`server/src/worlds_into_games/content/data/<name>/` (ADR-0052). The owner wants a stranger to make a
whole world in one folder, its pictures, sounds and look included. The client's build needs those, and
the server needs the texts.

On Render, each service had a `rootDir`, `server` and `client`. Files outside a service's `rootDir`
are not available to its build or while it runs. Whether a static site is an exception, its
documentation does not say.

## Decision

- Each world is `worlds/<name>/` at the repository's root. `SETTING` still names one by its folder.
- `WORLDS_DIR` names the folder of worlds. Its default is the repository's, found from the settings
  module's place, as the runs' folder is. An installed server has no repository around it, so
  `render.yaml` sets it.
- Neither Render service has a `rootDir`: commands and the publish path start at the repository's root.
  Each has a `buildFilter` with its own folder and `worlds/**`, so a change to one service does not
  deploy the other.
- This replaces the place ADR-0052 gives for settings; the rest of that decision stands.

## Consequences

- Whoever makes a world finds it at the top of the repository and never opens the source code.
- Pictures and sounds stay out of the Python package.
- **Worse:** an installed server without `WORLDS_DIR` does not start. The error names the variable.
- **Worse:** a change to a world deploys both services, and for some minutes one may run the older
  world.
- **Worse:** Render does not say that leaving `rootDir` out clears it on an existing service, so someone
  has to look in the dashboard (`.context/deployment.md`).
- Revisit if worlds are ever kept outside this repository, or if their pictures make cloning it slow.

## Alternatives considered

- **Leaving worlds in the server's package:** one Render service changes instead of two, but megabytes
  of pictures go into a Python wheel, the client's build reaches into the server's insides, and a
  storyteller digs through source code.
- **Keeping the server's `rootDir` and dropping only the site's:** `worlds/` lies outside `server/` too,
  so the running server could not read it.
- **Texts in the server, pictures and sounds in the client:** nothing moves, but a world is then two
  folders that have to agree.
