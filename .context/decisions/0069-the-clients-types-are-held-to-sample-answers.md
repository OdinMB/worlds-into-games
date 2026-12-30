---
id: ADR-0069
title: The client's hand-kept types are held to sample answers the server's tests write and commit
status: accepted
date: 2026-12-30
deciders: ["claude-code (AI)"]
context-repo: OdinMB/worlds-into-games
themes: [handover]
---

# ADR-0069 · The client's hand-kept types are held to sample answers the server's tests write and commit

## Context

About 30 shapes the API sends or takes are Pydantic models on the server and TypeScript interfaces in
`client/src/api/types.ts`, written by hand with comments of their own. Only the catalogue was checked
against real server output (ADR-0060). A field made nullable, a new value or a new kind on the server
passed the tests of both sides and would have shown first in play. No such drift was found when this was
decided. The client's type check has Node and no Python, and generated files are otherwise not committed.

## Decision

- The server's tests play roads through the routes on the rehearsal arbiter and write a few of the
  answers, and of the requests the server took, to `client/src/testing/serverSamples.ts`. It is
  committed. Each list in it `satisfies` its type of `types.ts`, so the client's type check fails where
  the two differ.
- `server/tests/test_api_samples.py` fails when the file is not what the server answers today, and names
  the command that writes it (`--write-samples`). A second test there fails when a case the answers' models
  allow, a null, a value, a kind or a filled list, is in no sample.
- The roads are played in the world `npm run world -- new` writes, not in a shipped one.
- `types.ts` stays hand-written.

## Consequences

- A change to a view is caught on the server's side first, and on the client's side once the file is
  written again.
- **Worse:** a change to a view, to the template of a new world or to the rehearsal's episodes needs the
  file written again, and shows in the diff as about 1,900 lines of data can.
- **Worse:** a state the rehearsal does not reach has to be set up by hand in `server/tests/api_samples.py`
  before a new case can be added.
- The two sides are compared by two commands, the server's tests and the client's type check; running one
  alone proves half.
- Revisit if the views change so often that writing `types.ts` by hand is the larger cost.

## Alternatives considered

- **Generating `types.ts` from the server's models:** no copy left to drift, but it needs a new
  development tool or a generator of our own, and the comments that explain the types to the client's
  reader would go.
- **The note "change both together" alone:** what there was. It holds nothing.
- **Playing in a shipped world:** every edit of that world's texts would make the file stale.
