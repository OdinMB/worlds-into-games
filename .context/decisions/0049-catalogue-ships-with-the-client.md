---
id: ADR-0049
title: The catalogue ships in the client as a committed JSON file that a server test holds to the content
status: superseded
superseded-by: ADR-0060
date: 2026-12-29
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: []
---

# ADR-0049 · The catalogue ships in the client as a committed JSON file that a server test holds to the content

## Context

The crew pick must be usable while the server still wakes, which takes about a minute on the free
plan. Until now the client fetched the catalogue (the crew, items, rites, customs and marks a
player may read) from the server before it drew anything. The static site's build sees only
`client/` and has only Node, while the content is YAML inside the server's package.

## Decision

- `scripts/write_catalogue.py` writes the server's own catalogue view of the content to
  `client/src/api/catalogue.json`, and `client/src/api/catalogue.ts` gives it the client's
  `Catalogue` type, so the client's type check reads the file too.
- The file is committed, as a named exception to the rule against committing generated files
  (`CLAUDE.md`), which the owner approved on 2026-12-28.
- `server/tests/test_catalogue_file.py` fails when the file differs from what the script would
  write, and names the command that rewrites it.
- `GET /api/content` stays, for the simulation harness.

## Consequences

- The crew pick draws without a request.
- **Worse:** a change to the content or to the catalogue view needs the script run again, and shows
  in two places in a diff.
- **Worse:** the site and the server deploy separately, so for some minutes after a release a page
  can hold an older catalogue than the server. The server still checks every id it is sent. Revisit
  this when content changes while players are on the road.

## Alternatives considered

- **Fetching it while the site builds:** the build would need the server awake, and could take the
  catalogue of the release before.
- **Reading the YAML in Vite:** `server/` lies outside the static site's root folder on Render, and
  the server's projection would be written a second time in JavaScript.
