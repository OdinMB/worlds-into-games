---
id: ADR-0021
title: The client receives only what the player may know, projected on the server
status: accepted
date: 2026-11-25
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0021 · The client receives only what the player may know, projected on the server

## Context

Run state and content hold the rolled parts, the consequence lists, the rumours' truth and the
wound cards, which the player must discover or never see, and the client is a public bundle: what
reaches it can be read by anyone with the browser's tools. Recon is the game's point (the owner's
"Every run differs": clues are the route to this run's answer).

## Decision

`api/views.py` is the only code that turns run state and content into a response or a telling's
event. It sends a challenge's fixed core (name, kind, picture, opening, signs, stakes), the
threshold's conditions, and what the crew know: the rumours heard, by their wording, never marked
true or false. It never sends a variant of a threshold not yet crossed (in the first playable all
are face-down; scouted parts come with the night), a consequence list or its `when`, a rumour's
pointer or truth, the hook before its reveal, or a wound card nobody holds. The catalogue carries
what the player sees anyway: crew, items, stances, rites and customs. A crossed threshold's
reveal names its rolled parts, their facts and its hook by design. A consequence travels as what
the crew gained or lost, in the story's words, with grave marked, never as a grade.

`server/tests/test_api_runs.py` plays a run through the API and asserts that no view or event
holds, for a threshold not yet crossed, any variant's id, facts or why, a clue, a consequence's
`when`, a hook, or an unheld wound card; it was seen to fail with a rumour's pointer or every
wound card planted in a view.

## Consequences

- The client's types mirror the views by hand (`client/src/api/types.ts`).
- **Worse:** anything new the player should see needs a view field first; the check holds only
  for the texts it lists, so a new kind of hidden content needs its line in the test.

## Alternatives considered

- **Sending the state and hiding it in the client:** anyone can read the bundle's responses.
