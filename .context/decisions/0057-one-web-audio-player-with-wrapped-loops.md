---
id: ADR-0057
title: The game's sound is one Web Audio player that loops wrapped mp3 buffers and drops what it cannot play in time
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [accessibility]
---

# ADR-0057 · The game's sound is one Web Audio player that loops wrapped mp3 buffers and drops what it cannot play in time

## Context

The owner approved 24 effects, two pieces of music and a wind, and wants the music to run without a gap.
Browsers refuse sound before a visitor's first click or key press, and iOS can stop it again later.
Older Safari versions do not play ogg. An mp3 begins with a little silence that decoders trim
differently, so an mp3 that simply repeats has an audible gap. The game is read as much as it is played:
a sound that comes late belongs to nothing any more.

## Decision

One player (`client/src/audio/player.ts`) owns one `AudioContext`, made at the first click or key press in
the game. Every file is mp3. A loop's file holds the loop's last half second, the loop, and its first
half second; the player loops the inner window of the loop's exact length, so a small shift is never
heard. A track once started runs on unheard and is faded in and out, never restarted.

Whatever cannot play is left out without a word: before the first gesture, while sound is off, while the
tab is hidden, when a file fails to load, and when an effect is not ready within a second. Nothing is
queued. Nothing is downloaded before sound may run, nor while it is switched off. No loop plays on a page
that has no control to stop it with.

## Consequences

- Sound never holds up the game and never shows an error, so nothing may be told by sound alone.
- Loops have no gap in any browser that plays mp3, whatever its decoder trims.
- **Worse:** a loop's length to the sample stands in `files.ts` and must match its file. A new track is
  made with the ffmpeg command in `.context/development.md`, not dropped into the folder.
- **Worse:** the decoded loops take about 58 MB of memory, and the music about 1.9 MB of download.
- **Worse:** a sound that is missing shows only in the browser's network list.
- Revisit when a track is much longer than a minute: a stream would then beat a buffer.

## Alternatives considered

- **`<audio loop>`:** simplest, with an audible gap at each turn.
- **ogg files:** no silence to work around, but Safari plays them only from 18.4 on.
- **An audio library:** a dependency for what about 200 lines do.
- **Queuing effects until they can play:** the sound of a page turned two seconds ago.
