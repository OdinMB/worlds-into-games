---
id: ADR-0063
title: A loop without a given length is made seamless by the player
status: accepted
date: 2026-12-29
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [handover]
---

# ADR-0063 · A loop without a given length is made seamless by the player

## Context

A world brings its own sounds (ADR-0059): two pieces of music, a sound that runs under both, and
effects. ADR-0057 has a loop's file carry half a second of itself at each end, and its length to the
sample stand in the code. That takes ffmpeg and a calculation, which cannot be asked of someone who has
an mp3 from a music generator. Looped as it is, such a file has a hole about once a minute, since an mp3
is padded with silence.

## Decision

- Where `book.yaml` gives a loop no `seconds`, the player blends the last two seconds of the file into the
  first two (`client/src/audio/seam.ts`) and loops the result whole. The two parts cross as sine and
  cosine, so that unlike pieces of music stay as loud together as each is alone.
- Where it gives them, ADR-0057 holds as before. This entry adds to that one: of what it decided, only
  that a loop's length stands in `files.ts` has changed, to `book.yaml`. Salt Caravan's three loops have a
  length.
- The sounds are looked up by name in the world's `sounds/`, the loops as `road`, `reading` and
  `background`. What is not there is silent, and a track that is not there still ends the one before it.
- The sounds of the book itself (a page turned, a choice, what was gained or lost) are the engine's and
  the same in every world.

## Consequences

- Any mp3 dropped into the folder under the right name plays, without a gap.
- A loop made this way is two seconds shorter than its file.
- **Worse:** music that fades out at its end, or whose beat does not fit the overlap, is heard to do so
  once a turn. A loop that has to be exact needs ADR-0057's way.
- **Worse:** a loop is held decoded, a minute of stereo in about 20 MB, and for a moment twice while its
  seam is made. Nothing stops an author from adding a piece of five minutes.
- **Worse:** a missing or misnamed sound is not an error. The world's tools have to point it out.
- **Worse:** how loud a loop is cannot be set; it is as loud as its file.
- Revisit if worlds want longer music than about a minute, which would take a stream (ADR-0057).

## Alternatives considered

- **Looping the file as it is:** an audible hole at each turn.
- **Making the seam when the world is built:** needs a decoder and an encoder for mp3 on the author's
  computer.
