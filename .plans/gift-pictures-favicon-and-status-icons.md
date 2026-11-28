---
plan-id: gift-pictures-favicon-and-status-icons
title: Gift pictures on Crew and the loadout cards, status icons beside the figures, picture descriptions for the redrawn art, a favicon
status: approved
created: 2026-11-28
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: []
decisions:
  - id: ADR-0028
    title: A small pictured mark opens a reading on tap, click or key and names itself in the cue tag on hover; the book has no separate tooltip
    status: proposed
    context: Gift pictures on the loadout cards need a hover and tap explanation (name, gift, cost) that works on a phone and by keyboard, and the book already has one popover system (usePicker, Reading) and a hover cue tag on every pick.
    decision: Each gift picture is a bare-icon pick (as the Exchange icon is) whose cue tag shows the gift's name on hover and focus, and whose press opens the page's Reading with the gift's picture, name, words and cost; no hover-only or CSS tooltip is added.
type: feature
complexity: complex
---

# Gift pictures, status icons, picture descriptions and a favicon

Confirmed by Odin Mühlenbein on 2026-11-28: every decision this plan states

Builds on the end state of `.plans/crew-spread-and-one-custom.md` (in flight): one Crew spread
(`CrewLeft` lineup, `CrewRight` with `Marks` and `Carries`), gift placards on a wide book, the
who-picker's `flagsOf` and `FlagIcon`, one custom.

Reviewed on 2026-11-28 by a simplicity reviewer, an architecture and conventions reviewer and one
cold correctness read; their findings are folded in (no gifts-only module holding every mark's
reading, `Entry.trait`, one source for the status words, the sheet prompt's exclusions, the
picture drawn once on a placard, badges only for gifts with art, `FilledCard`'s signature, the
cue tag's place and width, stale doc lines).

## Problem

The rite and custom pictures were redrawn, but their `picture.description` still describes the
old drawings, and the arbiter picks pictures for beats by those words. Gifts have no pictures
(only `traits/musa-work-whistle.webp` exists; `traitArt` is unused), so on the loadout cards a
player cannot see what a member brings without turning to Crew. Wounds and tonight's job show only
in the who-picker. The site has no favicon, and the Challenge spread carries a *Stepping forward*
label that says nothing.

## Approach

**The owner's requests (Odin Mühlenbein, 2026-11-28, in session; recorded as his):**

1. Bring the rites' and customs' `picture.description` in line with the redrawn pictures; old
   saved runs may stop matching the content hash, which he accepts.
2. A generated favicon in the style kit's look, wired through `client/index.html` (paid, cap
   $0.30).
3. A picture for every crew gift, generated several to a sheet and cut apart (paid; the agent
   proposes a $1.50 cap). Shown (a) beside each gift in the Crew views and (b) small on the
   member's figure on a loadout card, with a tooltip giving the gift (name, gift, cost) that
   works by tap and by keyboard.
4. An icon for each negative status (wound; tonight's job) on the loadout cards and in the Crew
   views (lineup and the selected member), reusing `flagsOf`.
5. Remove *Stepping forward* from the Challenge spread.

**The agent's choices (claude-code, AI):**

- **Descriptions (request 1).** Written from the pictures as they are, no blue (night is umber).
  The eight redrawn or edited (salt-ring, ask-leave-aloud, silent-hour, count-the-shares,
  first-water-to-the-ground, no-strangers-salt, no-whistling-after-dark, none-left-behind)
  change. Of the four not redrawn (bury-a-loaf, smoke-the-robes, no-true-names,
  debts-said-plain), three gain what the picture plainly shows beyond the words, and
  no-true-names stays:
  - `salt-ring`: *Four seated figures in headwraps inside a ring of white salt on dark ground,
    one letting salt fall from his hand, under an umber night with a crescent and two stars.*
  - `ask-leave-aloud`: *Two open hands raised palms out, sleeves at the wrists, before a low half
    sun; no figures.*
  - `bury-a-loaf`: *A kneeling figure lowering a round loaf into a small hole beside a roadside
    cairn, under an acacia, two walkers and a laden camel waiting behind.*
  - `silent-hour`: *Two figures in headwraps sitting cross-legged side by side, eyes closed, one
    with a finger to the lips, the other's hands shaping a sign.*
  - `count-the-shares`: *A knotted tally cord laid in a loop around five small heaps of white
    salt on a scrap of sand-coloured ground; no figures.*
  - `smoke-the-robes`: *Figures holding robes spread wide over a column of grey smoke rising from
    a ring of stones.*
  - `first-water-to-the-ground`: *A clay cup with a terracotta band, tipped, its water falling
    onto a scrap of cracked dry ground.*
  - `no-strangers-salt`: *A hand held palm down above an offered bowl heaped with salt; no
    figure.*
  - `no-whistling-after-dark`: *Closed lips with a thin crescent moon laid across them, on a scrap
    of umber night with three stars.*
  - `none-left-behind`: *Two walkers in headwraps hand in hand on a ridge, the one in front
    drawing the other on and pointing ahead.*
  - `debts-said-plain`: *An open hand held up with a knotted terracotta cord across the palm,
    before a caravan passing between wells.* (Its redraw stays a follow-up.)

  The content hash changes: a saved run loads with a logged warning (`run/store.py` 97), and an
  earlier eval run folder can no longer be resumed; neither is in flight. `PROMPT_VERSION` does not
  move (the prompt's wording is unchanged; only content changes).
- **Gift pictures: three sheets, cut apart (request 3).** 24 new pictures (Musa's work whistle
  exists and becomes the sheets' `-i` reference, `assets/paper/item-whistle.webp`, so the new ones
  match it). Two sheets of nine at 1536x1536 ("nine separate small emblems in a 3 by 3 grid") and
  one of six at 1536x1024 ("six separate small emblems in a 3 by 2 grid"), each cell about 512px.
  Prompt: the style block; "Subject: a sheet of <n> separate small still-life emblems in a <3 by 3
  | 3 by 2> grid, wide clear transparent space between them, each wholly inside its own cell, no
  grid lines, no labels, no numbers, no text"; then the cells in reading order; then "Each emblem
  is one object or small group only: no people, no faces, no full figures, no landscape, no
  ground strip, nothing that is not named for its cell"; then "Use the reference image for its
  cut-paper style, palette and finish only, not its subject." The style kit's blanket "no hands,
  no camels, no wells, no sky" is **not** used on a sheet, since cells name a camel, a well, a fist
  and stars; each cell names exactly what it may show. Cut with `edit-image`'s `crop.py` on the
  cell rectangles, `trim.py` for the transparent margin, padded square, resized to 512x512, WebP
  quality 90 with alpha, saved as `client/public/art/traits/<trait id>.webp`. A cell whose emblem
  crosses its line, repeats a neighbour, carries text or breaks the Imagery rules is redone alone
  at 1024x1024 with the same cell wording. **Cost:** about $0.20 a sheet and $0.09 a single (the
  last runs' budget-tool figures scaled by size), so about $0.60 for the sheets and up to $0.90
  with one sheet redone and three singles; **cap $1.50 by the budget tool**, stopping and
  reporting at the cap (a gift left without a picture simply shows none; see below).
  Alternatives: 24 single calls (about $2.20, rejected on cost, and the owner asked for sheets);
  one 5x5 sheet (rejected: 25 subjects in one prompt invites merged or miscounted cells, and one
  bad sheet loses everything). Each picture shows the gift, never its cost, as one clear object at
  22px. Suggested subjects, refined by eye:

  | Trait | Subject |
  |---|---|
  | halima-camel-tongue | a camel's head and neck bowed calm, a loose lead rope |
  | halima-few-words | a small clay oath-seal with one thumbprint |
  | musa-ready-verse | a reed pipe with three torn ribbons of song curling up |
  | musa-proud-name | a cairn of nine stacked stones |
  | tiziri-water-sense | a forked divining rod over a single drop of water |
  | tiziri-well-kin | a round stone well-mouth with a small bucket |
  | tiziri-dreamer | a rolled sleeping mat under a crescent and a drop of water |
  | daoud-strong-back | two salt slabs roped for a back-carry |
  | daoud-short-temper | a fist bound in cloth |
  | daoud-iron-faith | a hand-forged iron nail and an iron ring |
  | selma-water-keeper | a tall water jar with cup-marks and one cup |
  | selma-lost-brother | a small scrap of terracotta cloth caught on a thorn twig |
  | amastan-star-reader | three stars in a straight line over a staff laid flat |
  | amastan-always-first | a long staff pointing ahead with footprints in front of it |
  | amastan-wary-at-night | a tent flap tied shut under a crescent |
  | farida-born-haggler | a small balance scale with salt in one pan |
  | farida-appraisers-eye | a clear salt crystal beside a silver coin |
  | idir-quick-feet | a pair of worn sandals mid-leap with a puff of dust |
  | idir-new-hand | a blank clay tablet, unmarked |
  | zaid-cooks-tongue | a wooden tasting spoon with a pinch of spice |
  | zaid-fire-gatherer | a bundle of dry sticks with a bright flame |
  | zaid-full-pot | a big round cooking pot heaped full, two bowls beside it |
  | nour-ledger-mind | a clay tablet with tally marks and a reed stylus |
  | nour-counts-aloud | five small camels in single file, a terracotta dot over each |

- **Where gift pictures show (request 3).**
  - `paper.tsx` gains `GiftPic({ trait, className })` beside `ItemPic`: the trait's picture from
    `traitArt`, and `null` where it has none (never the bundle glyph, which means an item).
  - `crew/marks.ts`'s `Entry` gains an optional `trait` (the trait id), set by `entry()` for a
    `'Gift'` only (scars are `Trait`s too, but have no pictures), so no caller special-cases gifts.
  - `EntryReading` (one entry read: kind, name, words, cost) moves out of `CrewSpread.tsx` into a
    new `client/src/crew/EntryReading.tsx`, because the loadout card reads a gift with it too. It
    takes the optional `trait` and draws `GiftPic` at the entry's left, beside its head and words.
    This is the **only** place a gift placard's picture is drawn: the placard wraps
    `MarkReading`, which renders `EntryReading`. `MarkReading` stays in `CrewSpread.tsx`, its only
    caller. The Carries reading passes no `trait` and is unchanged.
  - Crew, compact: each gift chip carries a 22px `GiftPic` inline before its name, in the chip's
    children (as the card's item chip draws its `ItemPic`), not through `Pick`'s `before`.
  - A filled loadout card: the member's gifts that have a picture (`artOf(traitArt, id)` defined),
    each as a `GiftBadge`, in a row along the top of the figure, right-aligned, outside the
    *Choose who* button (a button may not hold buttons): about 26px on a wide book and 22px on a
    compact one, each with at least a 24px hit area. A gift without a picture gets no badge, so
    there is never an empty focusable button. Only gifts (the catalogue's traits), not scars.
- **The tooltip is the book's own popover (ADR-0028).** `GiftBadge({ name, member, busy?, onOpen
  })` in `controls.tsx` is built on `PickButton` as `ExchangeIcon` is: its cue is the gift's name,
  so hover and keyboard focus show the name in the umber cue tag (13px), and its label is *gift of
  <member>* (accessible name *Camel-Tongue: gift of Halima*). `PickProps.cue`'s doc comment and
  the file's header comment widen to say the cue tag may name what a bare icon holds. Pressing it
  (click, tap, Enter, Space) calls `toggle(anchor, { label: \`Gift: ${name}\`, body: <EntryReading
  kind="Gift" … trait={id} /> })`: the Reading is placed and kept on screen, focus goes inside,
  Escape returns focus, pressing again closes. Like `ReadingChip` it changes nothing, so it is
  never `busy` and opens while a threshold is told. Alternatives: a CSS tooltip on
  `:hover`/`:focus-visible` (rejected: iOS Safari does not focus a tapped button, so a tap shows
  nothing, and three lines at 13px near a page edge need the placement Reading already has); a new
  `Tooltip` component with hover delay (rejected: a second popover system beside `usePicker`, and
  the readings already carry this content on Crew). The badge's cue tag always sits below it
  (`.gift-badge::after`), since the badges are at the top of the page's first row and the *Choose
  who* cue is drawn above; the badge's size rule is `.card .gift-badge`, so the base `.card .pick{
  width:100% }` (`book.css` 356) does not stretch it.
- **Status icons (request 4).** `paper.tsx` gains `Flags({ flags })`: a cluster of `FlagIcon`s,
  `aria-hidden`, drawn and doing nothing. The icons are hidden from a screen reader, so the words
  beside them come from the same flags: `names.ts` gains `flagWords(flags)` beside `flagsOf`,
  giving *wounded*, *works a job tonight*, or *wounded and works a job tonight*, and `null` for
  none. `crewStatus` and `campStatus` cannot serve: each gives one standing, while a wounded member
  tending their own wound carries both flags (`camp/night.ts` 53-58; `names.test.ts` 67). Used:
  - (a) on a filled loadout card, top left of the figure, outside the button; the *Choose who*
    label becomes `<name>, <flagWords>` where there are flags (accessible name *Choose who:
    Daoud, wounded and works a job tonight*);
  - (b) in `CrewLeft`'s lineup, replacing the lone lantern cut-out (`.campfig .lantern`) where it
    hangs, the lantern and the bandage at the lantern's current height, one above the other; the
    link's label is `<name>, <flagWords>` where there are flags, else `campStatus` as now;
  - (c) in `CrewRight`'s header, beside the status word, with `flagWords` as visually hidden text
    where there are flags;
  - (d) the who-picker's `marks` (`ChallengeSpread.tsx` 206-209) becomes `<Flags>`, so all four
    draw the same way (its sub line keeps `forwardStatus`).
- **Stepping forward (request 5).** The label goes; `.crew-row` takes the page's top padding
  instead, checked by eye at the three sizes.
- **Favicon (request 2).** One generation at 1024x1024, `-b transparent`, `-i
  item-camel-bell.webp`: *A single laden camel in profile, umber, salt cakes roped on its back in
  sand and one terracotta saddle cloth, standing on a round torn disc of sand paper that fills the
  picture; bold simple shapes that read at sixteen pixels; no figures.* The opaque sand disc keeps
  it legible on dark and light tabs. At most three calls, **cap $0.30**. From it: `favicon.ico`
  (16, 32 and 48 px; `convert.py`, checked with `info.py`), `favicon-192.png`, and
  `apple-touch-icon.png` at 180x180 composited on a sand square (iOS fills transparency black).
  `index.html` links `favicon.ico` (`sizes="16x16 32x32 48x48"`), the 192px PNG
  (`type="image/png"`) and the apple touch icon. No SVG (the art is raster) and no web manifest
  (the game is not installable; nobody asked).
- **Growth in the Challenge file.** `ChallengeRight`'s filled card grows by the badges and flags,
  and the last review already rated `ChallengeRight` borderline (five picker builders). The filled
  card's markup moves into a `FilledCard` component in the same file:
  `FilledCard({ index, slot, data, toggle, onWho, onStance, onItem })`, where `data` is the page's
  `PageArgs['data']` (run, catalogue, form, busy; `named` is derived inside), `index` drives the
  rotations, and each `on*` is `(anchor) => void` or `null` (while told, or no item choices), so
  `ChallengeRight` does not grow. The `useLoadoutPickers` seam the review also named stays out of
  scope.
- **Debt named, not paid:** `book.css` (about 960 lines, flagged by the last review) gains the
  gift and flag rules beside the crew and card sections; splitting it while the in-flight build
  edits the same file would collide, so it stays a dedicated refactor plan.
- **What the parallel redesign makes obsolete:** that redesign removes camp jobs and the
  spent/weary status. Then the `'job'` flag goes, with its lantern icon on cards, in the lineup
  and in the who-picker. The surfaces this plan adds read only `flagsOf`, `flagWords` and `Flags`,
  so for them the redesign drops `'job'` from `Flag`, `flagsOf`, `flagWords` and `FlagIcon`'s
  lantern branch; the older `onJob` branches in `shapeOf`, `crewStatus`, `campStatus` and
  `forwardStatus` are its own to remove. Gift pictures, descriptions and the favicon are
  independent of it.

## Changes

| File | Change |
|------|--------|
| `server/src/narrative_rogue/content/data/salt_caravan/rites.yaml` | `picture.description` for salt-ring, ask-leave-aloud, bury-a-loaf, silent-hour, count-the-shares, smoke-the-robes as above |
| `server/src/narrative_rogue/content/data/salt_caravan/customs.yaml` | `picture.description` for first-water-to-the-ground, no-strangers-salt, no-whistling-after-dark, none-left-behind, debts-said-plain as above |
| `client/public/art/traits/*.webp` | 24 new gift pictures, 512x512, by trait id |
| `client/src/art.ts` | `traitArt` gains the 24 entries |
| `client/src/crew/marks.ts` | `Entry.trait?: string`, set by `entry()` for gifts |
| `client/src/crew/EntryReading.tsx` (new) | `EntryReading`, moved from `CrewSpread.tsx`, drawing `GiftPic` for an entry with a `trait` |
| `client/src/crew/CrewSpread.tsx` | Import `EntryReading`; gift chips draw `GiftPic` inline; `CrewLeft` lineup draws `Flags` in place of the lantern cut, label from `flagWords`; `CrewRight` header draws `Flags` with hidden `flagWords`; header comment (no "a lantern beside those on a job" alone) |
| `client/src/book/names.ts` | New `flagWords(flags)` |
| `client/src/book/controls.tsx` | New `GiftBadge` on `PickButton`; `PickProps.cue` doc and header comment |
| `client/src/book/paper.tsx` | New `GiftPic` beside `ItemPic`; new `Flags` beside `FlagIcon`; header comment |
| `client/src/challenge/ChallengeSpread.tsx` | Delete *Stepping forward*; filled card moves into `FilledCard` with `Flags` and the gift badges over the figure and the flagged *Choose who* label; who-picker `marks` through `Flags`; header comment |
| `client/src/book/book.css` | `.card-flags`, `.card-gifts`, `.card .gift-badge` (size, hit area, cue tag below); gift picture in `.mark-read` and in gift chips; `.campfig .flags` where `.campfig .lantern` was (deleted); flags in `.cr-head`; `.crew-row` top spacing |
| `client/public/favicon.ico`, `client/public/favicon-192.png`, `client/public/apple-touch-icon.png` | New |
| `client/index.html` | Three icon links |
| `.claude/skills/narrative-rogue-style/SKILL.md` | Challenge layout (~113: no *Stepping forward*; gift badges and flags on cards); Crew layout (~119: flags, not "a lantern beside those on a job"; gift pictures); line ~240 wording on the wait's crew if it names the lantern; Components (gift badge: bare-icon pick, cue tag names it, opens a reading; `Flags` on cards, lineup, Crew header and who-picker); Image generation (a Gift emblem row: sheets cut apart with their exclusion wording; the favicon); file table (`EntryReading.tsx`, favicon files) |
| `concept/decisions.md` | In the in-flight "Book structure" addendum, one dated line (owner's, 2026-11-28): gift pictures on Crew and on the loadout cards with their reading; status icons on cards and Crew; no *Stepping forward* |
| `.context/decisions/0028-<slug>.md`, `.context/decisions.md` | ADR-0028 promoted at implementation |

*`client/src/crew/EntryReading.tsx`* — *Responsibility:* one mark or carried item read as an
entry (kind, name, words, cost, a gift's picture), wherever the book reads one. *Exports:*
`EntryReading`.

## Tests

- `client/src/book/names.test.ts`: `flagWords` gives `null` for no flags, *wounded*, *works a job
  tonight*, and *wounded and works a job tonight* for both (the case `flagsOf` already covers at
  line 67).
- `client/src/crew/marks` tests if present, else none: `marks()` sets `trait` on gift entries and
  not on wounds or scars (one assertion beside the existing marks cases, wherever they live).
- No tests for the content, the pictures, the favicon, the markup or the CSS. Existing suites stay
  green (`pytest server/tests`, `npm run client:test`, both linters, the client type check and
  build).

Verified by eye at 844x390, a ~1037px book (1280x720) and 1440x900, on verification servers with
`ARBITER=rehearsal`, no `--reload`, free ports, never touching the owner's servers on 8000 and
5173–5175 and never writing `server/runs`: a card with a three-gift member and a wounded, on-job
member (badges and flags clear of each other and of the name chip; no page scrolls), a badge's
cue tag on hover, its reading by click, by Enter and by tap (touch emulation), Escape returning
focus; Crew's slips and chips with pictures inside their page at each size; the lineup's flags;
the favicon in the tab at 16px on a light and a dark tab.

## Out of Scope

- Pictures for scars, and a `trait.<id>` entry in the arbiter's picture menu.
- Redrawing *We Say Our Debts Plainly* (follow-up item; its description is corrected to what it
  shows).
- Gift pictures on the lineup figures or in the who-picker.
- Splitting `book.css` or extracting `useLoadoutPickers` (named above).
- A web manifest or SVG favicon.
- Anything of the parallel redesign (camp actions, spent/weary, resting places).
