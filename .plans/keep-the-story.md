---
plan-id: keep-the-story
title: A button at the run's end saves the finished run as one page the player keeps
status: in-progress
created: 2026-12-30
author: claude-code (AI)
repo: OdinMB/worlds-into-games
themes: []
decisions:
  - id: ADR-0071
    title: A kept story is one self-contained HTML file made in the player's browser
    status: proposed
    context: A finished run can be reread only in the browser that played it, and is deleted after 90 days without play.
    decision: The client builds the file from what the player was already sent and downloads it; the server gets no new route, stores nothing new and publishes nothing.
type: feature
complexity: complex
---

# Keep the story

## Problem

A finished run can be reread only in the same browser, *Set out again* gives up the only way back to it, and the
server deletes it after 90 days without play. The told story is what a run produces, and the player can neither
keep it nor show it to anyone.

**What the owner decided, 2026-12-30:** "yes, add", to "a 'Keep the story' button would save it as one readable
page to keep or share". Everything else here is the agent's.

## Approach

### What the player sees

**On the end page.** The left page's foot has two tickets of the same kind: *Keep the story* on the left, *Set
out again* in its place on the right. The first is new; nothing else on the spread moves. Pressing it:

1. The ticket reads *One moment…*, disabled, as a rule for a few seconds.
2. The browser downloads `salt-caravan-story.html`. A sand placard above the foot says so for 8 seconds: *The
   story travels with you now. Look for it among your downloads.* The ticket reads *Keep the story* again, and
   may be pressed again.
3. If anything failed, no file is made and the umber slip says: *Part of the story was lost on the way, so
   nothing was saved. Try it again.* It stays until the next press.

If the server has gone to sleep, the ticket waits for it, and after a second the slip says what it says elsewhere
(*The caravan is slow to stir. This can take a minute.*). Like every reading of the book, this wait has no end of
its own; the player can turn the page or set out again meanwhile. If the server falls away while it still counts
as awake, the attempt fails at once (3), and the next press waits.

| | Desktop (1440x900) | Phone, 844x390 |
|---|---|---|
| Tickets | far apart at the two sides of the foot | side by side, their inner padding trimmed so both fit |
| Message | in the open paper under the crew | over the last one or two crew lines, as a refusal is elsewhere |
| The file | goes to the downloads folder; opens in the browser | Android: a download notice, from which it can be opened or sent. iPhone: Safari asks first, then keeps it in Files, where it can be opened and shared |

Some apps' built-in browsers (a link opened inside a social app) may ignore a download without telling the page:
nothing arrives there though the placard shows. The page cannot detect that; it is a known limit.

**In the file,** one upright column, up to 42em wide, on a phone the whole width:

- the game's title, how the run ended (`arrived_title` or `failed_title`), and the five crew as small figures
  with name and old trade;
- each crossed threshold in order: *First threshold*, its name, its picture, its opening; before it, where the
  crew acted at a resting place, that place's name and what they did; then each step with its title, its beats
  (who, then the line) and what was gained or lost; the epilogue; what was given up and who stayed behind; what
  the crew said;
- the ending: its line, then one line for each of the crew, as on the end page;
- at the foot: *This story was told by an AI, from one player's choices.*, and a link to the game in the world's
  words (*Lead a caravan of your own*).

### A run that ended early

- **Too few can walk:** the end page has the same button. The file holds the thresholds crossed, the failed
  title and line, and who stayed behind where. It says nothing of the road not walked.
- **The player left** (*Begin a new run*): no button, since such a run shows no end page and no longer opens.
  Offering it there means changing that dialog; see "Out of scope".

### Decisions

**A file, made in the browser (ADR-0071).** The brief asks for it, and nothing found speaks against it.
*Rejected:* a page the server hosts, which publishes and stores more; the browser's own print dialog, which on a
phone takes several steps and gives a page that is poor to read there.

**HTML, not PDF or an image.** It reads well on any width, prints, and needs no library.

**Only what was sent before.** The page is written from the end page's `RunView` and the `PastView` of each
crossing (`GET /api/runs/{id}/history/{index}`), which hold no rolled part, hook or deciding line (ADR-0036).
The writer names each field it uses. It leaves out what a recon found, which the player did see but which may
spoil a threshold for whoever receives the file, and the run's id, which opens the run on the server.

**All or nothing.** The page is written only after every crossing, picture and font has arrived. One failure ends
the attempt with nothing saved. A page without some picture would be readable, but nobody could tell it from the
whole one. A retry reads everything again, since a read costs nothing.

**Pictures: the challenge plates and the crew, made small.** Up to 8 plates at 720px wide and 5 figures at 300px
tall, each drawn on a canvas over the page's sand and written as JPEG at quality 0.8. On the same sand they look
cut out, as in the book. *Rejected:* the original files, several MB in all; small WebP with transparency, which
Safari's canvas does not write, giving much larger PNGs instead; a picture for every beat, which would repeat the
same figures. A thing without a file gets no picture: the drawn stand-ins are React components and not worth
carrying over.

**Expected size: about 1 MB, at most 2 MB.** An estimate, since nothing could be measured while planning: plates
50 to 80 KB each, figures about 15 KB, two fonts 100 to 200 KB, text about 40 KB, plus a third for base64. M3
measures it; above 2 MB, the pictures' quality goes to 0.7.

**One layout, in the world's colours and faces.** Words stand on sand in both looks, as they do on placards. The
colours are read from the page's `--color-*` when saving, so they stay in one place. Small words are soot, mid or
umber, which reach 4.5 to 1 on sand in both looks (mid only just in paper); terracotta and sage only mark: rules,
drop caps, diamonds. Each look's `index.ts` also exports its two `faces`, beside its `outlines`. `keepStory` takes
them with `await import('@look')` when saving: a static import from a spread would load the look's styles before
the other spreads' and break the poster (`main.tsx` imports it last on purpose). *Rejected:* Georgia for every
world, which saves two fonts but makes the heist's page look like any other; an alias of its own for the faces.

**Nothing is loaded when it opens.** Everything is a `data:` address, and the file carries a policy that forbids
the rest: `default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'`. It has no script.

**Escaping by default.** The page is written with a small template tag, `html`, that escapes every value put into
it unless the value is itself a piece of markup. One exception, `raw`, is for the stylesheet alone, which holds
only our own rules, colours and fonts. *Rejected:* an `escape()` called by hand at each place, where one forgotten
call is a hole; React's server renderer, a large addition to the game's script.

**The link home is the address the player is on,** without its hash and query. It is right on the site, for a
world hosted alone and in development, and the build needs to know nothing.

**Which words belong to the world.** Three sentences are keys of `book.yaml`. *Keep the story*, *One moment…* and
the line on the AI name no world and stand in the client, as *Set out again* does; so no world can drop that line.

| Key | Default | Salt Caravan | The heist |
|---|---|---|---|
| `kept` | The story is saved. Look for it among your downloads. | The story travels with you now. Look for it among your downloads. | The story is out of the building. Look for it among your downloads. |
| `keep_failed` | The story did not arrive whole, so nothing was saved. Try it again. | Part of the story was lost on the way, so nothing was saved. Try it again. | The radio went quiet halfway through, so nothing was saved. Try it again. |
| `play_link` | Play it yourself | Lead a caravan of your own | Take a crew of your own into the bank |

**Leaving the page while it gathers.** The saving goes on and the file still arrives, also after *Set out again*,
which does not delete the run. Where the keeping stands is held outside the page, so whoever turns to a crossing
and back finds *One moment…* or the message, and cannot start a second download beside the first.

### What the owner may want to reverse

1. The file is an HTML page, not a PDF.
2. Pictures are one per threshold plus the crew, not one per beat.
3. What a recon found is left out, so as not to spoil thresholds for others.
4. The file says that an AI told the story.
5. It carries a link to the game.
6. The success message goes by itself after 8 seconds; on a phone it covers the last crew lines until then.
7. On phones it is a download, not the share sheet. The sheet must open right after a tap, and the crossings may
   take longer to arrive, so it could need a second tap.
8. A run left through *Begin a new run* can't be kept.
9. The wording of the three sentences.

## Changes

### M1. The sentences

| File | Change |
|---|---|
| `server/src/worlds_into_games/content/book.py` | `BookWords`: `kept`, `keep_failed`, `play_link`, each a `Sentence` with the default above, under "The two ends of a run" |
| `server/src/worlds_into_games/world_kit/template/book.yaml` | One line in the comment over `#words:` on where the three show; `scaffold.py` writes the sentences themselves from `BookWords` |
| `worlds/salt_caravan/book.yaml`, `worlds/long_weekend/book.yaml` | The three sentences, with a comment on where each shows |
| `worlds/*/generated/client.json` | Rewritten with `npm run world -- build <name>` for both |
| `client/src/world/world.ts` | `Words`: the three keys |

### M2. The page

| File | Change |
|---|---|
| `client/src/end/html.ts` (new) | *Responsibility:* text into HTML, escaped unless it is markup already. *Exports:* `html` (the tag; takes strings, numbers, pieces and lists of pieces), `raw`, `Markup` |
| `client/src/end/ending.ts` (new) | *Responsibility:* how a run's end is said. *Exports:* `endTitle`, `endLine`, `crewLine`, moved out of `EndSpread.tsx` with their helper, since the page and the file now both say it |
| `client/src/end/keptPage.ts` (new) | *Responsibility:* the finished run as one HTML document; pure. *Exports:* `keptPage(story: KeptStory): string`, `KeptStory` |
| `client/src/end/keptPage.css` (new) | The file's styles, imported as text (`?raw`): the column, type from 16px, `break-inside: avoid` on a beat, `break-after: avoid` on headings, `print-color-adjust: exact` on the sheet so that the pictures' sand meets sand in print, no desk around it in print. Its comments name no world: they ship with every game's script, which the build test searches |
| `client/src/end/EndSpread.tsx` | Uses `ending.ts`; no change to what it shows |

`KeptStory` holds the `EndedRun`, the `PastView[]`, each plate and figure as a `data:` address or null, the
colours, the two faces as `data:` addresses, and the game's address. `keptPage` reuses `fromParts`
(`episode/playback.ts`), `crossingOf` (`episode/crossing.ts`), `names`, `ordinal`, `speaksOf` and
`consequenceLabel` (`book/names.ts`), `QUIET` (`book/paper.tsx`), and `takenWords(...).said` (`rest/words.ts`) for
every action but a recon, of which it writes the action's name alone. *Given up:*, *stayed behind* and *What the
crew said* are written out again; three short labels are not worth sharing.

Headings: h1 the game; h2 each threshold and the ending; h3 the resting place, each step and *What the crew said*.
`lang="en"`, a viewport line, and a title of the game's and the ending's.

### M3. Gathering, saving, the button

| File | Change |
|---|---|
| `client/src/looks/paper/index.ts`, `client/src/looks/poster/index.ts` | Export `faces: { title, text }`, the latin regular `woff2` files imported with `?url&no-inline`: `im-fell-english-sc` and `im-fell-english`; `staatliches` and `spectral` |
| `client/src/end/embed.ts` (new) | *Responsibility:* files of the game as `data:` addresses. *Exports:* `fileData(url)` (an error on a bad status) and `pictureData(url, { width } or { height }, ground)` (canvas over `ground`, JPEG 0.8; trims the soft halo as the book's `#cut` filter does, alpha × 3.5 − 2.3; a picture that doesn't load is an error) |
| `client/src/end/keepStory.ts` (new) | *Responsibility:* one finished run into a saved file. *Exports:* `keepStory(run): Promise<void>`: the crossings one after another with `getPast(run.id, index)`, `index` from 0; then pictures (found with `fileOf`, `world/pictures.ts`) and faces; then `keptPage`; then the download (a `Blob`, an `<a download>`, the address released after a minute). The file's name is the game's title in lower-case letters, digits and hyphens plus `-story.html`, or `story.html` where the title leaves nothing |
| `client/src/end/useKeepStory.ts` (new) | *Responsibility:* where the keeping stands. *Exports:* `useKeepStory(run)`: `state` (`idle`, `keeping`, `kept`, `failed`), `problems` for the slip, `keep`. The state is one module-level value with the run's id, read with `useSyncExternalStore` as in `usePast.ts`; another run reads `idle`. `kept` returns to `idle` after 8 seconds. While `keeping`, `problems` is `slow_to_wake` when `useServer()` says `waking` |
| `client/src/end/EndSpread.tsx` | `EndLeft`: the ticket with `className="back"` in `Page`'s `back` slot, `problems` handed to `Page`, and a `role="status"` element always there, which holds the placard while `kept` |
| `client/src/end/end.css` | The placard above the foot, where a slip sits; under `@container book (max-width: 860px)` less padding inside the two tickets |
| `client/privacy/index.html` | In "Your game", a new paragraph: *At the end of a run you can save its story as a file. Your browser makes it and keeps it on your device; the file is not sent to us. It holds the story, the crew and a link to the game, nothing about you, and not your run's number. We cannot delete it for you.* "Last updated" becomes the day of this commit |

The privacy page goes into this commit, since this is the one that saves something. No sentence there becomes
untrue: local storage is untouched, and reading a crossing saves nothing on the server.

**Check in a browser** (`npm run dev -- rehearsal`, then `rehearsal long_weekend`):

- The end page at 1440x900, 844x390, 750x340 and 667x325, where the two tickets must not touch (some 260px in
  about 280px, by reckoning).
- The file from disk with the network off, at 390px wide and as a printed PDF, in both looks: no request in the
  network log, no edge to be seen around the pictures. Its size.
- The server stopped, with the end page already open: the first press says at once that nothing was saved; a
  second waits, and after a second the slip says the server is slow. Started again, the file arrives.
- Leave for a crossing while it waits, and come back: *One moment…* still stands.

A real iPhone and an Android phone are the owner's to try once.

### M4. The records

| File | Change |
|---|---|
| `.context/decisions/0071-…md`, `.context/decisions.md` | ADR-0071, promoted from the stub, with the measured size |
| `concept/decisions.md` | An entry with the owner's words, and the choices listed above as the agent's, awaiting his word |
| `.claude/skills/worlds-into-games-style/SKILL.md` | *The End* in "Spreads" and "The run end's roll and road": the second ticket and its messages; the kept page in "Where things live" |
| `.context/development.md` | "Another setting": a look's `index.ts` exports `faces` as well as `outlines` |
| `CLAUDE.md` | "Whose data this system holds": one clause, that the kept file is made in the browser and never sent |
| `.plans/2026-12-30_survey.md` | O2 out of the open items |

## Tests

Client, in the existing patterns (vitest; jsdom where a hook or a page is drawn):

- `html.test.ts`: a text with `<`, `&` and quotes comes out escaped, in an attribute too; a piece inside a piece
  is not escaped twice; a list is joined.
- `keptPage.test.ts`:
  - every beat, consequence, epilogue and crew line of two crossings is in the page, in order;
  - a crossing's text with `<script>` in it makes no element;
  - of a recon the action's name is there and its finds are not; the run's id is nowhere;
  - a run that ended early has the failed title and line, and who stayed behind;
  - a thing without a picture leaves no empty `img`;
  - every `src` and `url(...)` is a `data:` address, and the only `href` is the game's.
- `keptPage.otherworld.test.ts`: the heist's page has the heist's words and none of Salt Caravan's (the pattern of
  `App.otherworld.test.tsx`).
- `keepStory.test.ts`, with `embed.ts` and `getPast` mocked: saves once, with all crossings, under the game's name;
  saves nothing when the second crossing, a picture or a face fails.
- `embed.test.ts`: `fileData` refuses a bad status. `pictureData` needs a canvas, which jsdom lacks; it is checked
  in the browser.
- `EndSpread.test.tsx`: the ticket is disabled while keeping, still so after the page is left and drawn again;
  failure and success show the world's sentence, and success goes after 8 seconds; the slow server's sentence shows
  only while keeping.
- Existing and expected to hold: `promises.test.ts`, `world/build.test.ts` (each game holds its own look's fonts,
  no world's words in the code, the poster's rules last), `test_client_files.py`, `test_content_book.py` (Salt
  Caravan's sentences differ from the defaults), `test_world_kit.py`, and the prompt snapshots unchanged.

No tests for the wording, the styles or the colours.

## Out of scope

- A page hosted by the server or a public link: the owner was not asked.
- Keeping a run that is left before its end. It would belong in the *End this run?* dialog.
- The phone's share sheet, a PDF, or the drawn stand-ins in the file.
- A warning before *Set out again* that the story will be out of reach.
