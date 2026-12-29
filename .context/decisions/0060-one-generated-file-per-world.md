---
id: ADR-0060
title: What the client needs of a world is one generated file in its folder, held to its sources by a test
status: accepted
date: 2026-12-29
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
supersedes: ["ADR-0049"]
themes: [handover]
---

# ADR-0060 · What the client needs of a world is one generated file in its folder, held to its sources by a test

## Context

The client shipped one committed catalogue, `client/src/api/catalogue.json`, written from the content
(ADR-0049). Choosing another world overwrote it, and its test then failed by design. A world is also
to bring the game's own sentences, the book's title and colours, and the lengths of its loops, about
30 texts that were fixed in the client's code.

The static site's build on Render has Node and no Python, and Node reads no YAML without a new
dependency. The defaults for all that a world leaves out had to live in one place.

## Decision

- Each world has `generated/client.json` in its folder: the catalogue, the sentences, and the book's
  title, colours and loops, with every default filled in. `python -m worlds_into_games.world_kit build
  <name>` writes it, for a world a run can be played in, and it is committed.
- What a world says there comes from `book.yaml`, an optional file. It is apart from `setting.yaml`
  because the arbiter is told what that one says and nothing of this one, and it stays out of the
  content hash, so a reworded button marks no stored run as rolled on other content. The model and all
  neutral defaults are in `content/book.py`.
- A server test holds every world's file to what the tool would write.
- The client imports the chosen world's folder as `@world`, an alias one Vite plugin sets from
  `SETTING`. That plugin also limits what the dev server may hand out to the client's folder and that
  world's.
- Pictures and sounds are not listed in the file: the client's build looks for them in the folder.

## Consequences

- Choosing a world changes nothing that is committed, and the crew pick still draws without a request.
- **Worse:** a change to a world's texts needs the tool run again, and shows twice in a diff.
- **Worse:** `SETTING` has to be set for the server and for the client's build; set for one alone, the
  crew pick shows one world and the road another.
- **Worse:** the sentences' names stand in `content/book.py` and in `client/src/world/world.ts`, kept
  alike by hand; the type check catches a name the client has and the file lacks.
- As before, the site and the server deploy separately, so for some minutes a page can hold an older
  file than the server.
- Revisit if the client's build ever has Python, or if a world may be chosen while the game runs.

## Alternatives considered

- **Reading the YAML in Vite:** a new dependency, and the server's view of the content and all defaults
  written a second time in JavaScript.
- **A script that copies the chosen world into `client/public/`:** the copies go stale, and an edit
  needs another command before it shows.
- **The book's sentences in `setting.yaml`:** each reworded button would change the content hash, and
  the file would mix what the arbiter is told with what it is not.
- **Fetching the file from the server:** the crew pick would wait for a sleeping server, which ADR-0049
  was made to avoid.
