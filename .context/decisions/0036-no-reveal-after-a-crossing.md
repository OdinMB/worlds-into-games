---
id: ADR-0036
title: A crossed threshold's rolled parts, hook and deciding lines stay on the server; the told page sums up the crossing
status: accepted
date: 2026-11-29
deciders: ["Odin Mühlenbein"]
context-repo: worlds-into-games
---

# ADR-0036 · A crossed threshold's rolled parts, hook and deciding lines stay on the server; the told page sums up the crossing

## Context

The first-playable plan's question 12 (`.plans/completed/2026-11-25_first-playable.md`) put a
reveal after each threshold's epilogue: the threshold's three rolled parts turned face-up (their
facts), the hook its encounter drew (what the threshold "knew" of a crew member) and up to three
lines on what decided it, never a grade. Its purpose was that the player learns what the hidden
parts were, so recon pays on the next run. ADR-0021 counted it among what the player may know: "A
crossed threshold's reveal names its rolled parts, their facts and its hook by design."
`api/views.py` sent it as the `reveal` of `AftermathView`, which both the `told` event and a past
crossing read again from History (`GET /api/runs/{id}/history/{index}`) carry. The book redesign
put it behind a *Turned face-up* Read chip on the right page of *After the threshold*, beside the
epilogue, a *What the crew said* chip and a large told picture. Since ADR-0031, recon at a resting
place turns parts face-up and draws clues for thresholds ahead, and History's visit lines show
them.

After his play session of 2026-11-29 the owner found *After the threshold* unfinished, and the plan
`.plans/book-polish-and-two-gift-crew.md` put three options to him: A, a summary of the crossing
with the reveal written out (his lean, and the plan's draft); B, removing the spread; C, the
summary with the reveal as sentences and no prose. He chose A and changed it in session: the
reveal goes, in his words because "things that are true about the encounter and the player didn't
know before … should stay hidden". The plan's confirmation line, by Odin Mühlenbein on 2026-11-29,
names this as one of his two changes, and `concept/decisions.md` records it as his dated change.
No person's data is involved: the parts, the hooks and the arbiter's judgement are fixed game
content and the run's own record.

## Decision

A crossing has no reveal. A crossed threshold's rolled parts (their facts and why), the hook its
encounter drew and the arbiter's deciding lines stay on the server: `AftermathView`, carried by the
`told` event and by a past crossing's view, holds only the epilogue, the told picture and the
debrief, and `RevealView`, `RevealPartView`, `HookView` and `_reveal` are gone. What recon turned
face-up before the crossing still reaches the client, in History's visit lines (ADR-0031), since
the crew knew it before they crossed. The told page sums up the crossing instead: the epilogue,
then *The crossing*, every Gained and Lost of its steps with whom each fell on, what was given up
and who stayed behind; the told picture, smaller, at the top of the right page; what the crew said
stays a chip. The arbiter is unchanged: it still writes its aftermath and its judgement, the prompt
and `PROMPT_VERSION` did not move, and the deciding lines are still recorded on the run and read by
the evals, only never sent. This narrows ADR-0021: its sentence "A crossed threshold's reveal names
its rolled parts, their facts and its hook by design" no longer holds; the rest of ADR-0021 stands.
`server/tests/test_api_runs.py` holds it over a live run: no `told` event or past view holds a
rolled variant's why, its facts unless recon turned that part face-up, the hook's line or the
deciding lines (`_kept_once_told`, checked by
`test_a_crossed_threshold_keeps_its_parts_hook_and_deciding_lines_on_the_server` and after each
crossing of the road-ahead leak test); it was seen to fail with the reveal put back.

Taken by Odin Mühlenbein in session on 2026-11-29, as a change to the plan
`.plans/book-polish-and-two-gift-crew.md`, whose confirmation line records it.

## Consequences

- A player learns a threshold's hidden parts only through recon, never by crossing it. What the
  crew did not know stays unknown, as the owner wants, and recon is the one way to learn it.
- **Worse:** question 12's purpose is reversed. Crossing a threshold no longer teaches what was
  hidden for the next run, and the player can no longer set a rumour heard about a crossed
  threshold against the parts that were rolled.
- **Worse:** what stays hidden is the structured record, not everything the story says. The
  arbiter still writes its beats, epilogue and debrief knowing the rolled parts and the hook, and no
  prompt change asks it to hold them back. The guard matches the exact texts, so a paraphrase in the
  prose passes it.
- **Worse:** the unchanged prompt still tells the arbiter that the deciding lines are "for the
  reveal page after the story", a page that no longer exists; they now serve only the evals.
  Rewording it moves `PROMPT_VERSION` and needs the judge check, as dropping `aftermath` from the
  episode schema would.
- The summary repeats what the step slips just showed, and History repeats it again later.
- The run's record is unchanged; only what is sent changed, so saved runs keep everything and a
  reveal could come back without a migration.
- Revisit if playtests show recon going unused or crossings that feel arbitrary for want of knowing
  what decided them, if the prose turns out to name hidden facts routinely, or if the game wants a
  record across runs of the variants a player has met.

## Alternatives considered

- **A with the reveal written out on a wide book (the plan's draft)** — the owner kept A's summary
  and dropped the reveal: what was true about the encounter and unknown to the player stays hidden.
- **B. Remove the spread**, with the reveal kept only in a History re-reading, or nowhere — one
  spread fewer per threshold, but no summary of the crossing, the owner's lean; kept in
  re-readings, it would still send what he wants hidden.
- **C. What happened and why** — the summary with the reveal as sentences, and the epilogue and
  debrief out of the book: it gives the strongest learning signal, which is what the owner turned
  down, and drops prose he accepted ("Episode prose accepted").
- **Keeping the reveal as ADR-0021 had it** — the spread read as unfinished, and it shows the player
  what the owner wants hidden.
