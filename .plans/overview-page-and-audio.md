---
plan-id: overview-page-and-audio
title: An overview page before the game, legal pages, visit counts, and sound and music in the game
status: in-progress
created: 2026-12-28
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: [accessibility]
decisions:
  - id: ADR-0056
    title: The site is four HTML entries of one Vite build, and only the game's entry loads React
    status: proposed
    context: An overview and two legal pages come before the game and must open fast without the game's code.
    decision: Overview, legal notice and privacy page are plain HTML with small TypeScript modules at /, /imprint/ and /privacy/; the game moves to /play/ with its hash routes.
  - id: ADR-0057
    title: The game's sound is one Web Audio player that loops wrapped mp3 buffers and drops what it cannot play in time
    status: proposed
    context: Loops must be gapless in every browser, Safari included, and browsers refuse sound before a gesture.
    decision: Every file is mp3; a loop carries half a second of itself at each end and plays an inner window of its exact length; refused or late effects are dropped, never queued.
  - id: ADR-0058
    title: What the player does sounds where it happens; what comes to lie open sounds once its page has landed
    status: proposed
    context: A page is drawn live, still and copied, and the reader's state runs ahead of the page while a leaf turns.
    decision: PageTurn reports each turn and each spread that has landed; a pure function finds first-seen moments in landed spreads, and presses and server answers call the player directly.
type: feature
complexity: complex
---

# Overview page, legal pages, visit counts, and audio

## Problem

The site opens straight into the game: nothing says that it is an experiment in game design, there
is no legal notice or privacy page, and nobody can tell whether anyone visits. The game is silent,
although its sounds and music are approved.

## Settled by the owner (2026-12-28)

1. The overview page and both legal pages, in the design and words of
   `DOCS/2026-12-28_overview-page-v3/`. The page starts waking the server and says nothing about it.
2. Address and email are put together by JavaScript. **Never write either in plain text anywhere in
   this repository**, this plan and commit messages included. Nothing shows below the dark footer.
3. Simple Analytics, without cookies.
4. All 24 effects in `DOCS/2026-12-28_sound/sfx/`, both music tracks and the wind. The livelier track
   is for the road and the crew, the quiet one for reading an encounter and for resting places.
5. Settings for sound on or off, volume, and music apart from effects.
6. Arabian Nights-flavoured music, which overrides the style kit's "no pastiche" for music only.
7. ntfy alerts for failures and for people starting the game (built by the other plan).

Everything else here is the agent's choice.

## Order with the other plans

- Start once `.plans/host-on-free-render.md` is committed. The client code was read in that state.
- `.plans/completed/2026-12-28_separate-world-from-engine.md` (done) touches some of the same files (`render.yaml`, its test,
  `CLAUDE.md`, `README.md`, `.context/`, `concept/decisions.md`). Run the two one after the other, in
  either order. It reserves ADR-0052 to 0054. It creates the `world.md` and `guidance.md` the overview
  names, and its alerts carry only counts, as the privacy page says. Both must be done before the
  site goes live.

## Approach

### Pages (ADR-0056)

| Address | File | Loads |
|---|---|---|
| `/` | `client/index.html` | `src/site/overview.ts`, no React |
| `/play/` | `client/play/index.html` (today's `index.html`) | the game, `src/main.tsx` |
| `/imprint/` | `client/imprint/index.html` | `src/site/contact.ts` |
| `/privacy/` | `client/privacy/index.html` | `src/site/contact.ts` |

- **Hash routes survive.** `route.ts` sets `location.hash` and calls `replaceState` with a hash
  alone, so the path stays `/play/`. Art and API addresses start at the root.
- **Rewrites.** Render's docs say neither what `/play` nor what `/play/` serves, so `render.yaml` gets
  a rewrite to the page's `index.html` for both forms of all three. Files win over rules there, so one
  that is not needed does no harm. The `/*` rewrite goes: an unknown address is a 404, not a second
  overview. The site's own links always use the slash, which Vite's dev server needs too.
- **A returning player** gets in by the same button. Where `ownRun()` finds a run, both play buttons
  read *Back to your caravan*. An id can outlive its run, so the words promise nothing more, and the
  game already handles a run that is gone. *Rejected:* sending them straight to `/play/`, which would
  make the overview unreachable for them.
- **`useServer` moves out of `awake.ts`** into its own file, or the overview would load React.

*Rejected:* React for the static pages (ships React for three tabs, and the legal pages would be
blank without JavaScript); one app with a path switch (ties the overview to the game's bundle).

The footer is written out in three HTML files. That is accepted: it is five links, and sharing it
would need a build plugin.

### Visit counts

The overview and the game load `https://scripts.simpleanalyticscdn.com/latest.js` as it comes. It
counts a page when it opens, leaves `?…` and `#…` out of what it sends, and does not follow hash
changes unless told to (`data-mode="hash"`, never set here). So leafing through the book counts
nothing. *Rejected:* collection by hand under fixed paths, which would guard against something the
script does not do.

**Can the run id leak?** No. It never appears in an address: the game's hashes hold only spread
names, crew ids and numbers, and the id travels only in `/api/runs/<id>` requests.

The script does send from localhost, so that guard is ours: it loads only when `import.meta.env.PROD`
is true and the host is not `localhost`, an IP address or a name without a dot. It respects Do Not
Track by itself. The legal pages are not counted.

### Sound (ADR-0057)

**Files.** All mp3, which every browser decodes, in `client/public/audio/`:

| What | How | Weight |
|---|---|---|
| 24 effects | copied unchanged | 902 KB in all, 8 to 81 KB each |
| two tracks (68.6 s and 68.7 s) | mp3 96k stereo, wrapped | 836 KB and 837 KB |
| wind (25.0 s) | mp3 64k mono, wrapped | 209 KB |

mp3 adds a little silence at its start, and decoders differ in whether they trim it. So each loop
file holds the loop's last 0.5 s, the whole loop, then its first 0.5 s, and the player loops from
0.5 s for exactly the loop's length. Any shift under half a second is then inaudible. This was
trial-encoded and measured with ffmpeg, not yet heard in a browser. The command, for one track (the
others differ in `start_sample`, which is the loop's samples minus 22050):

```
ffmpeg -i music-c_caravan-of-nights.wav -filter_complex "[0:a]asplit=3[a][b][c];[a]atrim=start_sample=3001813,asetpts=PTS-STARTPTS[tail];[b]anull[body];[c]atrim=end_sample=22050,asetpts=PTS-STARTPTS[head];[tail][body][head]concat=n=3:v=0:a=1[out]" -map "[out]" -map_metadata -1 -c:a libmp3lame -b:a 96k caravan-of-nights.mp3
```

| Loop | Samples at 44.1 kHz | `start_sample` | Loop length in the player |
|---|---|---|---|
| caravan-of-nights | 3,023,863 | 3001813 | 68.568322 s |
| thousand-and-one | 3,028,983 | 3006933 | 68.684422 s |
| wind (add `-ac 1`, `-b:a 64k`) | 1,102,511 | 1080461 | 25.000249 s |

Decoded, the three take about 58 MB. *Rejected:* the ogg files (Safari plays them only from 18.4);
`<audio loop>` (audible gap).

**Starting.** Sound starts with the first click or key press in the game. A click on the overview
carries over only in some browsers, so the player tries at load where the browser reports an earlier
gesture (`navigator.userActivation?.hasBeenActive`) and otherwise waits. Nothing audio is downloaded
before that, nor while sound is off. The gesture listeners stay, because iOS can interrupt sound
later. A refusal is silent.

**Which track plays** follows the spread asked for, so the music starts to change as the page turns:

| Spread | Track |
|---|---|
| Crew pick, Challenge, The End | road (`caravan-of-nights`) |
| Steps with the wait, the told page, re-readings, the Resting place | quiet (`thousand-and-one`) |
| Crew, Items, Rites & Customs, History, Settings | whatever plays now; at first, road |

So leafing through the tabs never changes the music. A change is a 3 s crossfade. A track once
started keeps running unheard, so it is never restarted.

**A track not loaded yet** (the second loads when first wanted): the old one plays on until the new
one is decoded, then the crossfade starts, if that track is still the one wanted. A download or
decode that fails is silent and is tried again the next time the file is wanted.

**Wind counts as music.** It runs under both tracks and bridges the crossfade. Someone who turns
music off wants no continuous sound. Its gain is 0.3 of the music's: a starting value nobody has
heard yet (the owner's sound page had it at 0), one constant in `files.ts`.

**Defaults:** sound on, music 6 of 10, effects 8 of 10. Volume steps become gain as
`(step / 10)²`, since hearing is not linear. In the owner's sound page the music ran louder against
the effects; here it sits under reading.

### When each effect plays (ADR-0058)

| Effect | Moment | Lives in |
|---|---|---|
| Page turn | each leaf that starts to turn, the reduced-motion fade included | `PageTurn`, new `onTurn` |
| A choice made | an option chosen in any picker; a figure pressed or five drawn on the crew pick; a rest action sent with nothing to choose; sound switched on, a volume set | `usePicker.choose`, `CrewPickPage`, `chooseAndTake`, `SoundControls` |
| Set out | the server took it, on both Set out buttons | `App`'s `moves.setOut` and `moves.begin`, after `taken` |
| Crew member | chosen in the Challenge's who-picker, not already in that slot | `whoPicker.onChoose` |
| Encounter | a threshold's Challenge spread first lies open | derived |
| Gained, lost, grave | the consequence card of a live step first lies open | derived |

- **By tap,** a consequence is its own tap and sounds with it. Tapped while the page is still
  turning, it sounds when the page has landed. **All at once,** it sounds when the page showing it has
  landed, also where that is a later leaf.
- **Passed over:** a reader who turns on before the page has landed has not seen the card, and it is
  silent. It sounds if they go back to it, since that is when it first lies open.
- **Re-reading from History** has page turns and the quiet music only: nothing new happens there.
- A step that ended with nothing is silent. So is every step of a threshold **once it is untold**:
  its consequences do not count. One shown before the failure has sounded already.
- Going back to a step, or to the Challenge after an untold threshold, does not repeat its sound. A
  **new Set out** at the same threshold is a new telling, and its consequences sound again.
- After a reload nothing is remembered, so a consequence read again may sound once more.
- **Crew sounds stay rare:** one member at most once in 3 minutes, and any two at least 10 s apart.
  The choice's own small sound always plays.
- An encounter's sound waits for a Set out sound still playing, which matters only after the crew
  pick.
- An effect that is not ready within a second is dropped.

Sound never carries anything alone: each effect accompanies something already shown and, where it is
news, already announced to screen readers.

*Rejected:* a card sounding when its component mounts (it is drawn up to three times, and again on
each return); deriving from the requested spread (sounds up to 0.9 s before the card is seen);
deriving everything (a press is not state); reusing the record the live region keeps in `useReader`
(it marks a reveal as heard at once, on whatever leaf, before the page has landed).

### Controls

- **Settings, right page,** under *Reading*: *Sound*, a chip reading *On* or *Off*, built like the
  Reading chip above it. It opens a popover with a switch and two sliders, *Music and wind* and
  *Effects*, 0 to 10, where 0 reads *off*. One form at every size, so it also fits the compact book
  (up to 860px, which includes 844x390).
- **On the crew pick and at the run's end there is no Settings tab.** Sound that plays without a way
  to stop it would fail accessibility, so the gear stands in the same place there and opens the same
  popover, with the site links under the controls.
- **Site links** (*About this experiment*, *Legal notice*, *Privacy*) stand at the foot of the
  Settings left page and in the gear's popover. They open in a new tab, so a story being told stays
  open.
- **One owner for the popover.** `usePicker` gets a third kind beside picker and reading:
  `{ label, controls }`. Its anchor, focus return and `aria-expanded` then work as they do today. Tab
  moves among the controls, and the popover closes when focus leaves it, so two are never open.
- Native `<input type="range">` with `aria-valuetext`, and a `role="switch"` button: arrow keys, Home,
  End, Space and Enter work by themselves.

The settings are kept under `salt-caravan.sound` as JSON, written only once the player changes
something. `sound.ts` follows `pace.ts`, the only other setting kept in the browser; the two differ in
what they store and how they check it, so they share no code.

### What the privacy page claims, and what holds it

| Claim | Held by |
|---|---|
| Browser storage: the keys listed | A test compares the page's `salt-caravan.*` keys with those in the source |
| Nothing from other origins but Simple Analytics | A test over what HTML, CSS and scripts load; a network check in a browser |
| No cookies | No code sets one; first-deploy check that Render's answers carry no `Set-Cookie` |
| Address and email not in plain text | A test decodes them from the page and searches the client's sources |
| Nothing about the player sent to OpenAI, no run number | Read in the code: the request carries no user, id or metadata field |
| OpenAI keeps inputs for abuse detection only | `store: false`, from the other plan; the agreement and the 30 days are the owner's account, not checkable here |
| No one else receives the choices | `LANGSMITH_TRACING` fixed at `"false"` in `render.yaml`, held by a test. Switched on, it would send every encounter to LangSmith, which the page does not name |
| Alerts say nothing about a player | The other plan's fixed templates, which take only a count |
| Runs deleted after 90 days | `KEPT_DAYS` in `postgres_store.py` |
| Our server does not log your IP address | The server reads no forwarded address; first-deploy check of the access log |
| What Simple Analytics gets, keeps, and where | Its documentation, read 2026-12-28; the request itself, looked at in commit 3 |

**Words that change** against the mockup:

- *What your browser remembers* (commit 4): "Up to three entries … all there so that the game works as
  you left it", and a third item: `salt-caravan.sound`: "whether you want sound, and how loud. It
  never leaves your browser." The first two items stay.
- *ntfy* (commit 2): "Telling us when something breaks and when someone starts a game", receiving
  "Short messages from our server. Nothing about you, and not your run's number."
- *Visitor statistics* (commit 3): "to count visits to the overview and to the game", and one
  sentence: "If your browser asks not to be tracked, the visit is not counted." The page's list of
  totals names neither the time on a page nor how far it was scrolled. If the script sends either, the
  list says so.

**Corrections from the legal-pages check** (made after this plan was written, against the owner's
`side-project-legal` skill; they win over the mockup and over anything above that differs):

- *Your game.* The run number is not one "only your browser knows": the server gets it with each
  request, and its request log can hold it. Say "filed under a random number that your browser
  remembers", and that our logs can hold the number too, but nothing that says whose it is.
  Deletion runs when the server starts, not on day 90: say "When nobody has played a run for 90
  days, we delete it the next time our server starts, which happens often because it sleeps when
  nobody plays."
- *How long things are kept* (new, short): runs as above; our server's logs up to 14 days; the
  database's backups up to 7 days, so a deleted run can live on there that long. These are Render's
  longer periods, true on either of its plans.
- *The AI*: "sent to OpenAI Ireland Ltd., which processes it on our behalf under a data processing
  agreement. Data may be processed outside the EU, including in the USA, on the basis of the EU's
  standard contractual clauses or an adequacy decision. OpenAI does not use it to train its models,
  and keeps inputs and outputs for up to 30 days to detect abuse, or longer where the law requires
  it." Keep the sentence on what is not sent. True only with `store: false` on every call.
- *Visitor statistics*: Simple Analytics states that it keeps its data "in the EU", not "in the
  Netherlands" (its subprocessors are in three EU countries). Its documentation lists time on page,
  scroll depth, language and screen size as collected: commit 3 checks what the script sends and the
  page names it.
- *Render's row*: the site's files are served from a worldwide network; server and database are in
  Frankfurt.
- *Footer credit, mandatory on the free plan*, on all three pages and visible at every size:
  `<a href="https://www.simpleanalytics.com/?utm_source=HOSTNAME&utm_content=badge" target="_blank"
  rel="noopener" referrerpolicy="origin">Privacy-first analytics by Simple Analytics</a>`. Never
  `noreferrer`. `HOSTNAME` is the public host, not settled yet: take the static site's expected
  `onrender.com` name, keep it in one place that the build writes into the three pages if that is
  simple, and list it as a first-deploy check.
- *Tests* in `promises.test.ts`: both legal pages exist, every page (the game's Settings included)
  links to them, and the credit carries both `utm_` parameters.
- Simple Analytics needs a free slot (five sites on the free plan) and the site added by the owner:
  first-deploy step.
- No donate button in the footer: the owner has not been asked. Listed for him.

**"Last updated"** is written by hand in the page: the day its words last changed, so commits 2, 3 and
4 each set it. A build date would change without the words changing.

## Changes

### Commit 1: `useServer` on its own

| File | Change |
|---|---|
| `client/src/api/useServer.ts` (new) | The hook, moved. *Responsibility:* the server's state for React. *Exports:* `useServer`. |
| `client/src/api/awake.ts` | Loses the hook and its React import; exports `serverNow()` and `subscribeServer(listener)`. |
| `App.tsx`, `api/useRun.ts`, `start/CrewPickPage.tsx`, `api/awake.test.ts` | Imports. |

### Commit 2: the pages

| File | Change |
|---|---|
| `client/play/index.html` (new) | Today's `client/index.html`. |
| `client/index.html` | The overview, carried over from the mockup. All three comparison cases are written out in the HTML; without JavaScript all three show. Play buttons are links to `/play/`. Pictures come from `/art/…` with `width`, `height` and, below the first screen, `loading="lazy"`. The wires and icons are written out as SVG. |
| `client/imprint/index.html`, `client/privacy/index.html` (new) | The legal pages. |
| `client/src/site/site.css` (new) | *Responsibility:* what the three pages share: fonts, focus ring, footer, `html` in the footer's colour. |
| `client/src/site/overview.css`, `legal.css` (new) | Each page's own look from the mockup. `legal.css` keeps `min-height:100vh` (then `100dvh`) with the footer pushed to the bottom. |
| `client/src/site/overview.ts` (new) | *Responsibility:* the overview's behaviour: `wake()`, the example tabs (`aria-pressed`, `hidden`), and the play buttons' words, set on `pageshow` so that Back updates them. *Exports:* none. |
| `client/src/site/plain.ts` (new) | *Responsibility:* decoding the mockup's encoded values. *Exports:* `plain`. |
| `client/src/site/contact.ts` (new) | *Responsibility:* putting the decoded address and email into the page. *Exports:* none. |
| `client/package.json`, lock | `@fontsource-variable/gabarito`, `/rethink-sans`, `/fira-code`, each pinned at 6.0.0 (OFL-1.1). About 102 KB of latin files. The CSS names the families `… Variable`. |
| `client/vite.config.ts` | The four entries in `build.rolldownOptions.input`; `appType: 'mpa'`. |
| `render.yaml` | The six rewrites; `/*` goes; `LANGSMITH_TRACING` becomes `value: "false"` with the reason. The header comment follows. |
| `server/tests/test_render_blueprint.py` | Two checks: each `client/<folder>/index.html` outside `dist` has both rewrites and no rule catches everything; tracing is `"false"`. |
| `client/src/site/promises.test.ts` (new) | The three privacy guards. |

### Commit 3: visit counts

| File | Change |
|---|---|
| `client/src/analytics.ts` (new) | *Responsibility:* loading Simple Analytics on the real site only. *Exports:* `countVisit()`, `counts(production, hostname)`. A blocked script is ignored. |
| `client/src/site/overview.ts`, `client/src/main.tsx` | One call each. |
| `client/privacy/index.html` | The statistics words. Read the script (its readable form is `latest.dev.js`) for what it sends on opening and on leaving a page, and make the list true. |

### Commit 4: the player, not yet called

| File | Change |
|---|---|
| `client/public/audio/` (new) | `book/`, `outcomes/`, `encounters/<challenge id>.mp3`, `crew/<member id>.mp3`, `music/`. |
| `client/src/audio/files.ts` (new) | *Responsibility:* which file each sound is, by content id, and each loop's length and level. *Exports:* `Effect`, `Track`, `fileOf`, `LOOPS`, `outcomeEffect(consequence)` (grave before gained or lost). An id without a sound gives none. |
| `client/src/audio/player.ts` (new) | *Responsibility:* playing sound, whatever the browser allows. *Exports:* `createPlayer()`, `player` with `start()`, `play(effect)`, `playTrack(track)`. |
| `client/src/audio/pacing.ts` (new) | *Responsibility:* the game's rules on how often and in what order effects sound. *Exports:* `paced(past, effect, now)`, returning when to start it, or null to leave it out. Pure; `play` asks it. |
| `client/src/audio/sound.ts` (new) | *Responsibility:* the player's sound settings, kept in this browser. *Exports:* `getSound`, `setSound`, `subscribeSound`, `useSound`. Anything unreadable or out of range reads as the default. |
| `client/src/audio/track.ts` (new) | *Exports:* `trackFor(route \| null, playing)`; null is the crew pick. Pure. |
| `client/src/audio/moments.ts` (new) | *Responsibility:* what sounds because it is seen for the first time. *Exports:* `momentsOf(heard, spread)`, returning the new `heard` and the effect or none. Pure. |
| `client/src/book/spread.ts` | Takes the `Spread` type from `App.tsx`, exported: `moments.ts` needs it, and this file already holds what a spread is given. |
| `client/src/episode/reveal.ts`, `EpisodeSpreads.tsx` | `endingOpen(view)`: the ending is shown and its last leaf is open. `StepRight` uses it in place of its own test, so card and sound cannot drift apart. |
| `client/privacy/index.html` | The third storage entry, which `promises.test.ts` asks for from here on. |

`player.ts` in detail:

- One `AudioContext`, made on the first allowed start. Gains: music (both tracks and the wind),
  effects, one per track for the crossfade, one for the wind. Volume changes ramp over 50 ms.
- A crossfade ramps from the gain as it is now, so changing back halfway is smooth. `playTrack` with
  the track already playing does nothing.
- After the start it loads the wanted track, then the wind, the three book sounds and the three
  outcomes. Encounter and crew sounds load on first use.
- Hidden tab or sound off: `suspend()`. Visible and on: `resume()`, and again on the next gesture
  where the browser says no.

`moments.ts` remembers two things:

- **Encounters** by run id and position.
- **Outcomes** by step, for one telling. That record is emptied when the telling is another one: when
  `book.run` is a new object or `restarts` has grown. Run id, position and `restarts` alone are not
  enough: after an untold threshold the next Set out has the same position and `restarts` 0 again
  (`useTelling.ts` starts a fresh playback for each run object), and its outcomes would be silent.

An outcome needs a live `step` route, a playback not `untold`, `endingOpen(view)`, and a consequence.

### Commit 5: `ShownBook` moves out of `App.tsx`

| File | Change |
|---|---|
| `client/src/book/ShownBook.tsx` (new) | `ShownBook`, `useSpread` and `leafOf`, moved unchanged. `App.tsx` joins run, route and moves; the book on show is a second job, and commit 7 grows it. *Exports:* `ShownBook`. |
| `client/src/App.tsx` | Without them; its header comment follows. |

### Commit 6: the controls

| File | Change |
|---|---|
| `client/src/book/usePicker.tsx` | The third kind, `ControlsSpec`. |
| `client/src/book/Controls.tsx` (new) | *Responsibility:* the popover that holds controls, beside `Picker` and `Reading`: first control focused, Tab free, closed when focus leaves. *Exports:* `Controls`. |
| `client/src/settings/SoundControls.tsx` (new) | *Responsibility:* the switch and two sliders. Switching on, and the slider's native `change` event (on release, and after each key press), play the choice sound, so the level is heard. Switching off is silent. |
| `client/src/settings/SiteLinks.tsx` (new) | *Responsibility:* the three links out of the game, used in two places. |
| `client/src/settings/GearButton.tsx` (new) | *Responsibility:* the gear where there is no Settings tab: a button of class `tab` with `data-tab="settings"`, so it takes the tab's look, with its own `usePicker`. |
| `client/src/book/Tabs.tsx` | Exports `Gear`; takes a last child, which the run's end fills with `GearButton`. |
| `client/src/start/CrewPickPage.tsx` | `Book`'s `tabs` is `<div className="tabs">` holding `GearButton` alone. |
| `client/src/settings/SettingsSpread.tsx`, `settings.css` | The Sound chip, the links on the left page, the gear button's reset. Sliders: a deckled strip of `far` paper with a brass pin, at least 24px high to press, terracotta dashed focus ring. |

### Commit 7: sounds at their moments

| File | Change |
|---|---|
| `client/src/book/PageTurn.tsx` | Two optional props. `onTurn()` in the effect that starts a turn; `onLanded(value)` in an effect that runs when no turn is under way and the shown value is new. It still plays turns and knows nothing of sound. |
| `client/src/audio/useBookSounds.ts` (new) | *Responsibility:* the open book's derived sounds; holds `heard`. *Exports:* `useBookSounds()`, returning `onTurn` and `onLanded`. |
| `client/src/book/ShownBook.tsx` | Passes these to `PageTurn`. |
| `client/src/App.tsx` | The one place that sets the track, for book and crew pick alike; nothing while a remembered run is being opened. `moves.setOut` and `moves.begin` play Set out after `taken`, before the new page is drawn. |
| `client/src/main.tsx` | `player.start()`. |
| `client/src/book/usePicker.tsx`, `challenge/pickers.tsx`, `rest/restPicker.tsx`, `start/CrewPickPage.tsx` | One call each, as the table of effects says. |

Commits 4 to 7 go live together: before 7 the controls change nothing one can hear.

### Commit 8: documents

| File | Change |
|---|---|
| `.claude/skills/narrative-rogue-style/SKILL.md` | A *Sound* section (tracks, moments, cooldown, never the only carrier, labour and paper sounds, music's exception to "no pastiche" there and under "Avoid"); Settings, the gear on the crew pick and run end; "Where things live". One line: the kit does not cover the overview and legal pages. |
| `concept/decisions.md` | Two entries of 2026-12-28: the site before the game, and sound. Each separates the owner's decisions from the agent's. "Book structure" gets a dated pointer for Settings. |
| `.context/decisions/` and index | ADR-0056 to ADR-0058, promoted. |
| `.context/development.md` | The four addresses, `/play/` for playing locally, the ffmpeg command and where the masters are, fonts per page. |
| `.context/deployment.md` | The static site's addresses; `LANGSMITH_TRACING` is fixed, no longer typed in. First-deploy checks: the three pages with and without a slash; an unknown address is a 404; no `Set-Cookie`; no visitor address in the access log; the site is added in Simple Analytics, a visit to overview and game counts one each, and leafing through the book adds none; the privacy page's date. |
| `CLAUDE.md` | "Two things in `localStorage`" becomes three. Simple Analytics receives page views. The privacy page changes, with its date, whenever what is stored or sent changes. Address and email never in plain text. |
| `README.md` | The local address is `/play/`. |

## Tests

Client, in the project's Vitest patterns (`pace.test.ts` for stores, `renderHook` under jsdom). Each
comes with the commit that adds its subject.

- `sound.test.ts`: defaults; a stored value; broken JSON and out-of-range numbers; storage that throws.
- `track.test.ts`: each row of the track table; reference pages keep what plays.
- `pacing.test.ts`: one member within and after 3 minutes; two members within and after 10 s; an
  encounter starts when Set out ends; the rest at once.
- `moments.test.ts`: by tap; all at once on a first and a later leaf; a retold telling sounds again;
  **a second Set out after an untold threshold sounds again**; a card passed over sounds when gone back
  to; a step seen again, a re-reading, an untold threshold and an empty ending do not; Challenge once
  per threshold, also after an untold one.
- `player.test.ts`, a fresh `createPlayer()` per test, globals replaced with `vi.stubGlobal` and fake
  timers: nothing is fetched before a gesture or while sound is off; a refused start raises nothing and
  the next gesture tries again; the same track is not restarted and a change crossfades; a track still
  loading leaves the old one playing, and is not faded in once no longer wanted; a failed download is
  tried again when next wanted; hidden suspends, visible resumes; a late effect is dropped.
- `files.test.ts`: every crew member in the catalogue and every challenge in `challengeArt` has a
  sound whose file exists (`import.meta.glob` keys).
- `PageTurn.test.tsx` under jsdom, with `animate` and `matchMedia` stubbed: `onTurn` once per leaf;
  `onLanded` only after landing, with the value as it is then; at once for a value that changes in
  place; not for a spread left before it landed.
- `analytics.test.ts`: `counts` for development, localhost, an IP address and the real host.
- `site/promises.test.ts`: the storage keys; no other origin in anything that *loads* (`src`,
  stylesheet links, `url(…)`, imports, `fetch`), where plain links do not count; address and email
  nowhere in plain text. It reads files with `import.meta.glob` and `?raw`, the four HTML files named
  one by one so that `dist` is left out: `node:fs` would fail the client's type check.
- `SoundControls.test.tsx`: arrow key and switch change the setting; names and values are exposed.
- `Controls.test.tsx`: Tab moves among the controls; leaving closes; Escape returns focus.

None for wording or CSS.

**In a browser** (headless, server on `rehearsal`, before commits 2 and 7), at 844x390, 390x844 and
1280x800:

- Overview and legal pages: no sideways scroll; nothing below the footer on a tall window; the
  network list shows no other origin and no React on the overview.
- `/play/` keeps its hash through a reload, Back and a page turn.
- Settings spread, crew pick and run end: nothing spills, no text under 13px, the popover fits. At
  390x844 the book itself stays as small as it is today (phones are held sideways); what must work
  there is the gear and its popover.
- Controls by keyboard alone.

**By ear, the owner's:** loop seams, balance, the wind's level, how often sounds come, and an iPhone,
where the silent switch mutes the game. An agent cannot judge these.

## Plan review (2026-12-28)

Three AI reviewers. They disagreed once: simplicity would drop the rewrites as guesses, architecture
wanted more of them. Kept, for both forms: if Render does not serve a folder's page, the game itself
is a 404, and four more lines in `render.yaml` cost nothing. Pages and sound stay in one plan, as asked
for; commits 1 to 3 can go live without the rest.

## Out of Scope

- New or changed audio, and evening out the loudness of the effects, which differ by about 12 dB. The
  owner approved them as they are.
- Counting game starts in Simple Analytics; ntfy does that.
- A description and preview picture for shared links, a German version, a custom 404 page.
- Server code, the ntfy alerts, and the deploy itself.
- Sounds for beats, items, rites and resting places: none exist.
- **A likely bug that is there today:** `useReader.ts` tells tellings apart by run id, position and
  `restarts`, the key that fails above. After an untold threshold the next Set out seems to start with
  the lost story's reading place, so its first beats may show without a tap and without being
  announced. Read in the code, not reproduced; it deserves its own fix and test.
