---
id: ADR-0071
title: A kept story is one self-contained HTML file made in the player's browser
status: accepted
date: 2026-12-30
deciders: ["claude-code (AI)"]
context-repo: OdinMB/worlds-into-games
themes: []
---

# ADR-0071 · A kept story is one self-contained HTML file made in the player's browser

## Context

A finished run could be reread only in the browser that played it, *Set out again* gave up the only way back to
it (ADR-0048), and the server deletes a run after 90 days without play. The owner approved a *Keep the story*
button that saves the run "as one readable page to keep or share", and left open how the page is made and what
it holds.

The server's route for one crossing already sends what the player was told and nothing a threshold hid
(ADR-0021, ADR-0036). The pictures of a road are several MB in their original size. Players are anonymous, and
the privacy page says what is stored about a run.

## Decision

- The client makes the file: it reads the crossings again, takes in the pictures and the look's two fonts as
  `data:` addresses, writes one HTML document and hands it to the browser as a download. The server gets no new
  route, stores nothing new and publishes nothing.
- The file loads nothing and has no script; a policy inside it forbids both. Every text put into it is escaped
  unless it is a piece of the page itself (`client/src/end/html.ts`).
- It leaves out two things the player had: what a recon found, which would spoil a threshold for whoever gets
  the file, and the run's id, which opens the run on the server.
- It is all or nothing. If a crossing, a picture or a font does not arrive, no file is made and the page says so.
- Pictures are one per threshold and one per crew member, drawn small on the page's own sand and written as
  JPEG. A thing the world has no picture of gets none in the file, where a page of the game would draw a
  stand-in (ADR-0061).
- The look is taken in when saving, by a late import: an early one would load a look's styles before those of
  the spreads, which they must follow (ADR-0066).

## Consequences

- A story outlives the run, the browser and the site, and can be sent to anyone as a file.
- A look exports its two `faces` beside its `outlines`.
- **Worse:** the page is a second telling of an episode, written apart from the React pages. A new part of a
  crossing has to be added in `client/src/end/keptPage.ts` as well, and nothing fails if it is forgotten.
- **Worse:** a file once saved cannot be corrected or taken back.
- **Worse:** jsdom has no canvas, so no test covers how pictures are drawn; it is checked by eye in a browser.
- **Worse:** a browser that garbles what is read from a canvas, to hinder tracking, puts noise in place of the
  pictures, and a browser inside another app may ignore the download; the page notices neither.
- **Worse:** a run with a crossing whose challenge the world has since dropped cannot be kept.
- The size was reckoned at about 1 MB and not measured when this was written. The fonts are 117 KB for
  the paper look and 40 KB for the poster look, before a third is added for `data:`.
- Revisit if files come out above 2 MB, if players ask for a link instead of a file, or if a world's pictures
  are SVG files without a size of their own, which a canvas may not draw.

## Alternatives considered

- **A page the server hosts, under a link:** easier to share, but it publishes stories, stores more and would
  need a rule for how long and a way to take one down.
- **The browser's print dialog:** no code to write, but on a phone it takes several steps and gives a page that
  is poor to read there.
- **A PDF or an image:** a library for the one, and neither adapts to a phone's width.
- **The original pictures:** simpler and untouched, but several MB a file.
- **A file with gaps where something did not arrive:** readable, but nobody could tell it from a whole one.
