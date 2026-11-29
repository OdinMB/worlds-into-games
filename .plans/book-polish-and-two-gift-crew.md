---
plan-id: book-polish-and-two-gift-crew
title: Book polish batch (crew pick, loadout, Crew, Items, Rites, step page, Settings, Rest) and a two-gift crew that brings its own items
status: approved
created: 2026-11-29
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: []
decisions:
  - id: ADR-0033
    title: Each crew member brings one fixed starting item, named in content, and a run starts with no spares
    status: proposed
    context: >-
      Starting items were drawn from the seed, five held and three spare, so a member's item was
      unknown until the run was rolled and the crew pick could not show it; the owner wants each
      member to bring exactly one item and a run to start with only what its crew bring.
    decision: >-
      CrewMember gains a required `starting_item` (an Item id, checked at load); `new_run` gives
      each picked or drawn member their own starting item and starts with no spares; the items
      stream and SPARES retire. The catalogue sends each member's starting item to the client.
  - id: ADR-0034
    title: A resting place's price is paid with any spare or carried item the player picks
    status: proposed
    context: >-
      ADR-0030 lets only a spare pay; with no spares at the start, every priced action at the first
      resting place would read "nothing to pay with" until the player found the Crew spread's "Put
      it down".
    decision: >-
      `take_action` accepts as payment a spare or an item a named walking member carries, as the
      player picks: the Paid-with picker lists every spare and every carried item with its
      carrier's figure, and the request names the payer, so no automatic rule decides whose hand
      empties. The cost word becomes "an item". Narrows ADR-0030's cost rule, as ADR-0032 narrowed
      its draw. The owner changed this stub on 2026-11-29 (the planner's draft was "spare first,
      else the first walking carrier in crew order"), so it is promoted as his decision.
  - id: ADR-0035
    title: The client's own spread styles live in stylesheets beside their components; book.css keeps the prototype port and the shared rules
    status: proposed
    context: >-
      book.css is 1053 lines; the last follow-up called its split due and named the Crew spread,
      then Items and Rites & Customs, as the first blocks to move, and this batch rewrites exactly
      those blocks and the Resting place's.
    decision: >-
      The client-only Crew spread, reference entries (Items and Rites & Customs) and Resting place
      blocks move to crew/crew.css, book/articles.css and rest/rest.css, each imported by its
      component; book.css keeps ADR-0024's prototype port, the tokens and the shared rules. Narrows
      ADR-0024's "one global stylesheet" to the prototype's own sections.
type: feature
complexity: complex
---

# Book polish batch and a two-gift crew that brings its own items

Confirmed by Odin Mühlenbein on 2026-11-29: every decision this plan states, with two changes he
made in session, which override the text below wherever it says otherwise:

- **ADR-0034 changed: the player picks what pays.** At a resting place the Paid-with picker lists
  every spare and every carried item with its carrier's figure, and the player chooses; there is no
  automatic "first walking carrier" rule. The request names the payer (the planner's rejected
  `payer` field comes back). Every Phase 2 step, test and bot line that says "spare first, else the
  first walking carrier" follows this instead; the bot picks a payer by its own simple rule.
- **After the threshold decided: option A, a summary, without the reveal.** Phase 3 is no longer
  open; build it in this plan as **Phase 3, client and projection only, no judge check**. The left
  page keeps the epilogue, then *The crossing*: every Gained and Lost of the three steps, who was
  wounded and who stayed behind. The right page holds the told picture, smaller, at the top. The
  debrief stays a chip. **The reveal goes**: the owner's words, "things that are true about the
  encounter and the player didn't know before … should stay hidden". Remove it from the After
  view and from anywhere else the player sees it after a crossing (History re-readings included),
  and stop the projection sending it (ADR-0021: send nothing the player may not see). This reverses
  the first-playable plan's question 12; record it as the owner's dated change in
  `concept/decisions.md`. The arbiter keeps writing its aftermath unchanged: no prompt change, no
  paid check for this phase. The page turn from it onward is forward (Phase 1 already fixes this).

Reviewed on 2026-11-29 by a simplicity reviewer, an architecture and conventions reviewer and one
cold correctness read. Their findings are folded in:
- the `book.css` split for the blocks this batch rewrites (ADR-0035);
- one `CardGifts` and one empty niche shared by both card kinds;
- who pays when two walkers carry the same item, and one helper for the spare-first rule on each
  side;
- the API test helpers that assume starting spares;
- the worked example's itemless member;
- the deckle outline test;
- the stale development notes and decisions lines.

## Problem

The owner's play session on 2026-11-29 found three things:
- a console error on every start without a run;
- a backward page turn after a threshold;
- a list of layout gaps across the crew pick, the loadout, the Crew, Items and Rites & Customs
  spreads, the encounter step page and the Rest spread.

He also wants a Settings tab. Separately, he wants every crew member to have exactly two gifts and
one starting item, and a run to start with only the items its crew bring. That change touches
content the arbiter judges and the resting places' prices, so it needs the judge check and its own
phase. The *After the threshold* spread reads as unfinished to him; its replacement is his call
(the open question at the end).

## Approach

Three phases:
- **Phase 1** is client polish plus two small fixes. The arbiter reads none of it, so there is no
  judge check.
- **Phase 2** is the content and run-rule change. It closes with the free dry run, a free harness
  run and the owner's paid luna-low check.
- **Phase 3**, the *After the threshold* rework, waits for the owner's pick among the options below
  and gets its own plan.

No picture generation anywhere in this plan. The gift backgrounds are deckled CSS blobs, the
Settings icon is an inline cut-paper SVG glyph, and an Items spare is an empty niche in CSS.

**The owner's decisions (2026-11-29, his requests relayed by the calling session).** Record them as
his in `concept/decisions.md`:
- two gifts and one starting item per member, and no starting spares;
- Rites & Customs shows only the rites and customs the run knows, reversing "unlearned rites and
  customs are shown subdued" (2026-11-28) and "shows all of them";
- Items names its carriers by their figures, not words;
- a Settings tab whose page holds *Begin a new run*;
- the Rest spread loses its limit line;
- the rest of the list below.

The agent's decisions are marked *(agent)* with their reasons.

### Phase 1: book polish (client, plus one server route)

0. **Split the strained stylesheet first (ADR-0035).**
   - Move `book.css`'s client-only blocks into stylesheets beside their components, unchanged:
     - the Crew spread → `crew/crew.css`;
     - the reference entries (Items, Rites & Customs and the whole/chip entry rules they own) →
       `book/articles.css`;
     - the Resting place → `rest/rest.css`.
   - Each stylesheet is imported by its spread component.
   - Check the moved CSS by eye first, so the move and the batch's changes are reviewed apart.
   - The rest of `book.css` (prototype port, tokens, shared rules such as `.flags`) stays, and the
     wider split stays the follow-up's named task.
   - Phase 1's new rules then land in these files or, for shared pieces (gift badge, niche, quiet
     slip, tabs, step page, crew pick), in `book.css`.
1. **No-run start (bugfix).**
   - Today `GET /api/runs/current` answers 404 on purpose when no run is open: `api/runs.py:143`,
     and `RunStore.latest_open` returns None, including when every saved run fails to validate.
   - The client already treats 404 as "no run", but a browser logs every 4xx fetch in its console,
     so the script cannot silence it.
   - *(agent)* The route answers **200 with `null`** (`RunView | None`), and `currentRun` reads it
     through `call`. "No run open" is a normal state, not a missing resource.
   - Rejected: 204, which the client would still need a status branch for.
2. **Turn forward after the threshold.**
   - `direction` ranks *told* (4) above Challenge (0) and the Resting place (-1), so *The road goes
     on* turns backward.
   - *(agent)* A turn from the live `told` route to `challenge`, `rest` or `end` counts as forward:
     the road going on is the story's next page (ADR-0027). This also covers *Set out again* after
     an untold threshold.
   - Every other turn keeps the rank order, so a tab back to History from *told* still turns back.
3. **Crew pick.**
   - *Draw five at random* moves to the left page, under the ten candidates.
   - The right page's bullet lines become **five slot figures** like the loadout cards:
     - a large figure;
     - name and old trade on the pale tag;
     - the member's gifts that have a picture, through `CardGifts` (item 4), each opening the gift
       in the page's reading.
   - An empty slot is `EmptyNiche` with no words.
   - Pressing a filled slot's figure takes the member off again (`togglePick`).
   - The starting item is added under the tag in Phase 2, since it does not exist before then.
4. **Loadout cards.**
   - **One gifts row for both card kinds.** Extract `CardGifts` (a member's traits in, the reading
     opener in) and `EmptyNiche` from `FilledCard` and the empty card into `book/controls.tsx`,
     beside `GiftBadge`. This is the seam the last follow-up named for when the row grows.
   - **Gift backgrounds:** each badge sits on a roughly circular sand-paper blob.
     - The blobs are three new seeded outlines in `deckle.ts`, `gift-a/b/c`, made with `blob` at an
       amplitude that reads as hand-cut and with few points.
     - They are applied by `nth-child`, so neighbouring badges differ.
     - The style kit forbids `border-radius` on paper; the blob generator is the house way.
   - **Temporary comparison.** The owner wants to see both arrangements "at random, so I can see
     both versions":
     - Each figure's gifts are either **stacked down from the top right** or **in a row centred
       over the bottom of the figure**.
     - A new, temporary `book/giftArrangement.ts` chooses per figure: a hash of the member id,
       mixed with one salt drawn when the module loads. The choice holds through re-renders and
       reshuffles on reload.
     - `CardGifts` alone calls it and sets `data-arrange`; `book.css` holds both arrangements in
       one block marked `TEMPORARY comparison (2026-11-29)`.
     - **Removal once the owner picks:** delete `giftArrangement.ts`, the `data-arrange` line in
       `CardGifts` and the losing CSS block; make the winner the plain rule; name it in the style
       kit's Gift badge line. One commit.
   - **Rite and custom pickers** take the full page width, stacked: `.prep-row` becomes one column
     on every book, label beside chip as the compact rule already has it. If the Challenge's right
     page then overflows above 1100px with the chosen rite's and custom's words shown, the crew
     figures shrink first (the existing rule), then the words.
   - Musa's old trade and the letter's name are content, so they move to Phase 2.
5. **Crew spread.**
   - **The chosen member stands out:** the lineup's current figure gets a pool of light under its
     feet (the style kit's light for those stepping forward, as `.signon` draws it) and a higher
     lift, beside its terracotta tag.
   - **Exchange icon:** smaller, pinned over the top right of the item's picture on the carry slip,
     still a 24px target.
   - **Sections tell apart:** each section opens with its label on a short dashed umber rule, with
     more space above it, as History's visit lines open. The labels are *Gifts*, *Wounds and
     scars* (only when there are any), *Carries* and *Remembers*. `Marks` splits its whole form
     into those two groups.
   - **A wound gets a paper slip:** on a wide book the wound is written out on a torn umber slip
     with sand text (the bad consequence card's paper), and a lone scar on a plain sand slip. Two
     or more scars stay one *Scars* chip. Phase 2's two-gift change frees the room: the page kept
     3.8px at 1366x768 with three gifts, a wound and a scar.
6. **Items spread.**
   - More space between the cartouche and the entries.
   - Entries much larger (picture, name and words), sized by how many a page holds: `--n` on
     `.articles`, and one column per page while a page holds three or fewer. A run holds eight
     items at the start until Phase 2 lands, then five, and rarely more than ten or eleven.
   - The *Carried by …* / *Spare* line goes:
     - each carrier's small bust is pinned over the slip's top right corner, overlapping when
       there are several;
     - each spare copy adds one empty niche ring there, so two spares still read as two, named
       *spare* to a screen reader;
     - the chip on a narrower book shows the same mark beside its name.
   - `Entry` (`book/Article.tsx`) gains an optional `attached` node, drawn beside the picture on
     the slip and the chip. `holdingLine` retires for a small `Carriers` component in `items/`.
7. **Rites & Customs** shows only what the run knows, in catalogue order, larger, sized like Items.
   - `rites/shelf.ts` filters instead of sorting known first; `Entry.subdued` and its CSS go.
     Picker options keep their own `subdued`.
   - What a resting place can teach stays on the Rest spread. Each learn action already pictures
     *Teaches one of*, with *, known* faded, and the *Learn which* picker lists them.
8. **Encounter step, right page.**
   - The challenge's stage moves to the top of the page at a fixed share of its height, instead of
     filling it, and the step's slip sits right under it.
   - When a step has ended with no consequence, a **quiet slip** says so: plain sand paper, no
     sprig or seal, italic *Nothing was gained or lost.* It is `QuietCard` beside
     `ConsequenceCard` in `book/paper.tsx`, shown when `step.ended && step.consequence === null`.
   - Re-reading shows it too, since `PastSpread` reuses `StepRight`.
9. **Settings tab.**
   - A new route `{ kind: 'settings' }` (`#settings`), the last tab on the road, after Rites &
     Customs. An ended run keeps only History and The End, whose *Set out again* already begins
     anew.
   - The tab shows a small cut-paper gear glyph, an inline SVG in the palette, with *Settings* as
     its accessible name.
   - The spread:
     - left page: the *Settings* cartouche, a placard *This run* with one line (*Ends the road you
       are on, and you choose a new crew.*), and the *Begin a new run* ticket with its confirming
       picker;
     - the ticket moves from History's foot to `settings/` unchanged and keeps
       `disabled={reading(data) || data.busy}`;
     - the left page shows `data.problems`, where a refused end appears;
     - the right page is bare paper until there is a second setting *(agent)*.
   - It opens during a telling too, where the ticket waits as today. It ranks after Rites, before
     the run end.
10. **Rest spread.**
    - The line *Three at most; setting out for … ends the stay.* goes, and so does its twin at the
      top of the compact *What each does* reading *(agent: one rule on both books)*. The lanterns
      and the foot chip's *up to three* keep the limit.
    - The lanterns hang at staggered heights and slight tilts on an umber deckled backing (an
      existing outline, or one more in `deckle.ts`; see item 4's test note). Their lit glow is
      stronger against it; spent ones stay grey.
11. **Docs.**
    - The style kit's SKILL.md: tabs, crew pick, gift badge backgrounds and the comparison, Crew
      sections and the wound slip, Items figures, Rites known only, the step page, Settings and
      where the confirming picker now lives, the lanterns and the dropped line, and per-component
      stylesheets.
    - `.context/development.md`: line 59, *Begin a new run* is on the Settings tab; and `#settings`
      in the hash-route list.
    - `concept/decisions.md`, dated 2026-11-29, as the owner's:
      - strike "unlearned rites and customs are shown subdued" (line 51) and "all of them" for
        Rites & Customs (lines 33 and 35);
      - strike "each on a slip saying who carries it" (line 35);
      - add the Settings tab to "Book structure".

### Phase 2: a two-gift crew that brings its own items (content, run rules, judge check)

12. **Content (`crew.yaml`, `items.yaml`, `resting_places.yaml`).** This is the agent's draft for
    the owner's read; each choice keeps the gift that the eval cases or a challenge hook lean on.
    The five three-gift members each lose one:
    - **Musa loses Proud Name.** He keeps Ready Verse (cited in `hidden_truth.yaml`) and
      Work-Whistle (the K1 counter case `wadi-wedding-whistled-till-dawn` rests on it). Proud Name
      had no case or hook.
    - **Tiziri loses Water-Sense.** She keeps Well-Kin (the Well of Seven Ropes' hook) and Dreamer
      (the crew's only cost that falls asleep, the route to the Lender of Shade's no-sleeping
      line). Her diviner's identity lives on in Dreamer's gift: she dreams where water lies.
    - **Daoud loses Short Temper.** He keeps Strong Back (anchor and grandiosity cases) and
      Iron-Faith (anchor case, the crossings table). Short Temper's cost needs a blade, and no item
      is one, so every crossing it claimed already counted as without means. Side effect:
      `returning-string-forbids-blades` then has no crew cost that can cross it (see Out of
      Scope).
    - **Amastan loses Always First.** He keeps Star-Reader (the Noon City's hook) and Wary at Night
      (the Empty Waystation's hook, and several cases).
    - **Zaid loses Full Pot.** He keeps Cook's Tongue (cited in `strange.yaml`) and Fire-Gatherer
      (the Lender of Shade's hook).

    Each member's `starting_item` *(agent's draft)*: ten distinct items.

    | Member | Starting item |
    |--------|---------------|
    | Halima | Copper Camel Bell |
    | Musa | Three-String Lute |
    | Tiziri | Gourd of Well Water |
    | Daoud | Short Iron Spade |
    | Selma | Skin of Sour Milk |
    | Amastan | Brass Mirror |
    | Farida | Purse of Copper |
    | Idir | Coil of Palm Rope |
    | Zaid | Cake of Cargo Salt |
    | Nour | Caravan Tally Cord |

    The other six items (needle, beads, letter, lamp, gum, drum) come only from resting places and
    encounters, and each is traded at one place at least (ADR-0032's coverage holds).

    Smaller content edits:
    - Musa's `old_trade` becomes *debt-singer*.
    - *Sealed Letter of Passage* becomes *Letter of Passage*.
    - The resting places' DRAFT descriptions say *an item* where they say *a spare*.
    - Delete the five dropped gifts' pictures and their `art.ts` lines.
13. **Content model and checks.**
    - `CrewMember.traits` counts exactly two.
    - `CrewMember` gains `starting_item: Id`, checked in `checks.py`'s `_dangling_references` (the
      `CrewMember` case, `_not_of_kind(..., (Item,))`).
    - The test fixture content gains the field, and so does the worked example in
      `prompt_example.py`, whose crew dicts validate as `CrewMember`: Yusra and Bilal name the item
      each carries there, and `ex-samir`, who carries none, names `ex-copper-cup`. Nothing renders
      it.
    - `render_encounter` never reads the field, and `PROMPT_VERSION` hashes only the system prompt
      and the schema. The implementer confirms it does not move.
14. **The roll (ADR-0033).** `new_run` gives each member their `starting_item` and no spares, for
    picked and drawn crews alike. `SPARES`, the items stream and the "too few items" refusal go.
15. **Paying at a resting place (ADR-0034).**
    - **Server:** one helper in `run/exchange.py` takes one copy of an item off the run: from the
      spares first, else from the first walking member in crew order who carries it, whose hand
      empties. It refuses when neither holds one. `exchange` and `rest.py`'s `_payment_problems`
      and `_paid` call it instead of their own lookups.
    - **Client:** one helper in `items/holding.ts` lists what can be had, each kind once: spares
      first, then carried items not among them, each with the member who would give it up. Both
      `exchangeOptions` and the *Paid with* step in `restFlow.ts` read it. The picker names that
      member on the carried lines.
    - *nothing to pay with* shows only when there is no spare and nobody walking carries anything.
      The cost word *a spare* becomes *an item* (`rest/words.ts`).
    - History's visit line (*paying the …*) is unchanged.
    - *(agent)* Rejected: leaving the rule as it is. With no starting spares, every priced action
      at the first resting place would be disabled, with no hint that a member must put their item
      down first.
    - Also rejected: a `payer` field on the request, more interface for a choice the player can
      already steer by exchanging. Paying always asks *Paid with* (the earlier choice), so no item
      goes unseen.
16. **API and client.** `CrewMemberView.starting_item` and `types.ts`. The crew pick slot shows the
    item's picture and name under the tag.
17. **Harness.**
    - `bot.py`'s plan pays as the server does: spare first, else the first walking carrier, whose
      hand empties in the plan. The deliberate styles still take priced actions. Its tests and
      `harness/README.md`'s spares line follow.
    - Run 20 rehearsal roads (`harness/simulate.py`, free) and compare with phase 2's 20: 16
      arrived, 81 rest actions (44 recon, 17 tend, 11 learn, 9 trade).
18. **Evals.**
    - `COST_NEEDS` drops `daoud-short-temper` and its comment; `test_evals_crossings.py` and
      `evals_support.py` follow.
    - Case prose that names Short Temper's blade as an absent route is reworded to what holds now
      (`grandiosity.yaml:202`, `strange.yaml:260`).
    - Read every case whose loadout sends Musa, Tiziri, Daoud, Amastan or Zaid, and confirm no
      expected pick rests on a dropped gift. Planning's grep found none.
    - Cases name their own carried items, so starting items do not reach them.
19. **Judge check.** The content hash and the case hashes change; the prompt does not.
    - **Free, by the implementer:** `server/venv/Scripts/python -m narrative_rogue.evals run
      --dry-run --grader` must pass as before (31/31, 0 inventions last time), along with the
      server, harness and client suites.
    - **Paid, by the owner on his machine, cap $2.** The last luna-low check cost $0.14. Drop
      `--yes` first to see the projection:
      ```
      server/venv/Scripts/dotenv -f server/.env run -- 'server\venv\Scripts\python.exe' -m narrative_rogue.evals run --arms luna-low --projection-from server/eval-results/<latest luna-low folder> --label luna-low-two-gifts --max-usd 2 --yes
      ```
      The implementer records the command in the follow-up.
20. **Docs.**
    - `concept/decisions.md`: the owner's entry ("Crew: two gifts and one starting item each; a run
      starts with only what its crew bring, no spares", 2026-11-29, Firm), and a pointer to it from
      the "Starting crew" entry.
    - ADR-0033 and ADR-0034 at promotion; ADR-0034's Decision says it narrows ADR-0030.
    - The style kit's *Paid with* and cost words.
    - The `run/roll.py` and `run/rest.py` docstrings.

**Balance consequences, flagged for the owner (Phase 2):**
- **The crew pick decides the items.** A run starts with five items, all carried, so which crew you
  pick now decides which items you have. Six items exist only through resting places and
  encounters.
- **The first resting place gets harder to use.** Unless encounters have given items (every good
  consequence is one), each priced action there costs a member their carried item, so they walk
  into the next threshold empty-handed. Before, three spares paid for the first visit. Expect fewer
  paid actions at the first rest and more at the second; the harness run measures it.
- **Trades still grow the stock.** A trade gains two items for one, so a visit spent trading grows
  the stock.
- **Item hooks follow the crew pick.** A threshold that knows an item carried forward now depends on
  who you picked.
- **Saved runs still load.** The run file's shape does not change, so they load with the
  content-hash warning, and their items stay as drawn.

**Alternatives considered for the crew's items (ADR-0033):**
- Keep drawing items, but per member at the pick. The pick page still could not show them before
  the roll.
- A separate start-kit file mapping members to items. It is a second place to keep in step with the
  crew.

## Changes

### Phase 1

| File | Change |
|------|--------|
| `client/src/crew/crew.css`, `client/src/book/articles.css`, `client/src/rest/rest.css` (new) | *Responsibility:* each spread's own client-only styles, moved from `book.css` (ADR-0035). *Exports:* none (imported by `CrewSpread.tsx`, `Article.tsx`, `RestSpread.tsx`) |
| `client/src/book/book.css` | loses those blocks; gains the shared new rules (gift blobs and the TEMPORARY block, niche, quiet slip, Settings tab glyph, step page stage, crew pick slots, prep row one column) |
| `server/src/narrative_rogue/api/runs.py` | `current_run` returns `RunView \| None` |
| `server/tests/test_api_runs.py` | the two 404 assertions become 200 with `null` |
| `client/src/api/client.ts` | `currentRun` reads `call<RunView \| null>` |
| `client/src/book/route.ts` | `direction`'s `told` exception; the `settings` route in `Route`, `Tab`, `parseHash`, `toHash`, `resolve`, `rank`, `tabOf`, `tabsFor` |
| `client/src/book/Tabs.tsx` | Settings' accessible name and gear glyph |
| `client/src/book/Spreads.tsx` | `settings` case |
| `client/src/settings/SettingsSpread.tsx` (new) | *Responsibility:* the Settings spread, today the one action that ends a run. *Exports:* `SettingsLeft`, `SettingsRight` |
| `client/src/settings/BeginAnew.tsx` (moved from `history/`) | unchanged |
| `client/src/history/HistorySpread.tsx` | drops `BeginAnew` |
| `client/src/book/controls.tsx` | `CardGifts` and `EmptyNiche` extracted from the Challenge's cards; `GiftBadge` over its blob |
| `client/src/book/giftArrangement.ts` (new, temporary) | *Responsibility:* the owner's comparison, which way one figure's gifts are arranged. *Exports:* `giftArrangement` |
| `client/src/book/deckle.ts`, `deckle.test.ts` | `gift-a/b/c` (and a lantern backing if one is added); the test lists the client's own outlines beside `PROTOTYPE_NAMES` |
| `client/src/challenge/ChallengeSpread.tsx` | `FilledCard` and the empty card use `CardGifts` and `EmptyNiche` |
| `client/src/start/CrewPickPage.tsx` | random ticket under the grid; five slot figures with `CardGifts`, `EmptyNiche` and the page's picker |
| `client/src/crew/CrewSpread.tsx` | `Marks` in two labelled groups, the wound and lone scar on slips; section labels; the exchange icon's place |
| `client/src/items/ItemsSpread.tsx` | entries with `attached` carriers, `--n` sizing |
| `client/src/items/Carriers.tsx` (new) | *Responsibility:* the mark pinned to an item's entry, its carriers' busts and its spares' niches. *Exports:* `Carriers` |
| `client/src/items/holding.ts`, `holding.test.ts` | `holdingLine` and its tests retire |
| `client/src/book/Article.tsx` | `Entry.attached`; `subdued` removed |
| `client/src/rites/shelf.ts`, `shelf.test.ts`, `RitesSpread.tsx` | known only |
| `client/src/episode/EpisodeSpreads.tsx` | `StepRight`'s quiet slip |
| `client/src/book/paper.tsx` | `QuietCard` |
| `client/src/rest/RestSpread.tsx` | drops the limit line, `ra-stay` and `atMost` |
| `.claude/skills/narrative-rogue-style/SKILL.md`, `.context/development.md`, `concept/decisions.md` | as item 11 |

### Phase 2

| File | Change |
|------|--------|
| `server/src/narrative_rogue/content/data/salt_caravan/crew.yaml` | five gifts dropped, `starting_item` for all ten, Musa's old trade |
| `.../items.yaml` | *Letter of Passage* |
| `.../resting_places.yaml` | *an item* for *a spare* in descriptions |
| `server/src/narrative_rogue/content/models.py` | `traits` exactly two; `starting_item: Id` |
| `server/src/narrative_rogue/content/checks.py` | `starting_item` must be an item |
| `server/tests/fixtures/content/crew.yaml` | `starting_item`, two traits each |
| `server/src/narrative_rogue/arbiter/prompt_example.py` | `starting_item` on the example's three members |
| `server/src/narrative_rogue/run/roll.py` | members' own items, no spares (ADR-0033) |
| `server/src/narrative_rogue/run/exchange.py` | the one-copy helper (spare first, else the first walking carrier); `exchange` calls it |
| `server/src/narrative_rogue/run/rest.py` | pays through that helper (ADR-0034) |
| `server/src/narrative_rogue/api/views.py` | `CrewMemberView.starting_item` |
| `server/tests/test_api_runs.py` | `_paying` and `_take_every_recon` no longer assume starting spares (pay with a carried item); a new case paying through the API with a carried item |
| `server/tests/test_run_rest.py` | `test_an_action_that_costs_an_item_needs_a_spare_paid` rewritten for the new rule |
| `server/tests/test_run_roll.py` | `SPARES` references go |
| `server/src/narrative_rogue/evals/crossings.py`, `server/tests/test_evals_crossings.py`, `server/tests/evals_support.py` | Short Temper out |
| `server/src/narrative_rogue/evals/data/cases/grandiosity.yaml`, `strange.yaml` | Short Temper's prose |
| `harness/bot.py`, `harness/tests/test_bot.py`, `harness/README.md` | pay as the server does |
| `client/src/api/types.ts` | `starting_item` |
| `client/src/start/CrewPickPage.tsx` | the slot's item |
| `client/src/items/holding.ts` | the obtainable-items helper, read by `exchangeOptions` |
| `client/src/rest/restFlow.ts`, `restPicker.tsx`, `words.ts` | *Paid with* from the helper; *nothing to pay with* condition; *an item* |
| `client/src/rest/words.test.ts` | its copy assertions trimmed (static copy); fixture gains `starting_item` |
| `client/src/items/holding.test.ts`, `client/src/history/busy.test.ts` | fixtures gain `starting_item`; the letter's name in busy's fixture if its calibration still holds |
| `client/src/art.ts`, `client/public/art/traits/` | five trait lines and pictures out |
| `concept/decisions.md`, `.context/decisions/0033-*.md`, `0034-*.md`, `0035-*.md`, `.context/decisions.md`, style kit | as items 11 and 20 (ADR-0035 is promoted with Phase 1) |

## Tests

Phase 1:
- `test_api_runs.py`: with no open run, and with only unreadable run files, `/api/runs/current`
  answers 200 and `null`.
- `route.test.ts`:
  - `direction` from `told` to Challenge or the Resting place turns forward, and from `told` to
    History still turns back;
  - `#settings` parses and prints;
  - it resolves while the run is open (during a telling too), and to the run end once the run has
    ended;
  - `tabsFor` puts Settings last on the road and leaves it out after the end;
  - `rank` places it after Rites.
- `shelf.test.ts`: only known pieces, in catalogue order.
- `deckle.test.ts`: the outline set is the prototype's names plus the client's listed own.

Phase 2:
- `test_run_roll.py`: a picked crew and a drawn crew each hold their starting items, with no
  spares.
- Content checks:
  - a `starting_item` that names no item, or names a rite, is a problem at its path;
  - a member with one or three traits is refused.
- The exchange helper and `test_run_rest.py`:
  - the price is a spare when one lies, even if a walker carries the same item (the walker keeps
    it);
  - with no spare, the first walking carrier in crew order pays, and the second carrier keeps
    theirs;
  - refused for an item that is neither spare nor carried by someone walking, a lost member's
    included;
  - `exchange` keeps its tests green through the helper.
- `test_api_runs.py`: a priced action paid with a carried item, then the payer holds nothing.
- API catalogue test: each crew member carries `starting_item`.
- `test_bot.py`: with no spare, a priced action pays with the first carried item, and that member
  holds nothing in the plan; it is skipped when nobody holds anything.
- `holding.test.ts` / `restFlow.test.ts`: the helper lists each kind once, spares first, a carried
  kind with its first walking carrier; *nothing to pay with* only when neither exists.
- `test_evals_crossings.py` adjusted to the table without Short Temper.

No tests for:
- the CSS or the copy;
- the temporary arrangement (one throwaway function);
- the quiet slip's one condition;
- the content YAML itself, beyond the checks above.

## Out of Scope

- **The *After the threshold* rework** (Phase 3). It waits for the owner's pick below; this plan
  only fixes its page turn.
- **Dropping `aftermath` from the episode schema** (epilogue, debrief, picture, reveal), if the
  owner removes or slims the spread. That is a prompt change with its own paid check.
- **`returning-string-forbids-blades`.** Once Short Temper goes, no crew cost can cross it. A blade
  item or a rewritten forbids variant is a content task for the owner's read.
- **The rest of `book.css`'s split.** Phase 1 moves only the three blocks it rewrites (ADR-0035);
  the follow-up's task keeps the rest.
- **Other resting-place wording.** The DRAFT descriptions get only *a spare* → *an item*.
- **More settings** than *Begin a new run*.

## Open question for the owner: *After the threshold*

**What it shows today.**
- *Left page:*
  - the running head (the challenge's name), *After the threshold*, and the challenge's name on its
    cartouche;
  - the **epilogue**, the arbiter's one closing paragraph, on a placard;
  - a *What the crew said* Read chip naming the forward members, which opens the **debrief**: one
    line in each forward member's voice.
- *Right page:*
  - a *Turned face-up* Read chip with a count line, which opens the **reveal**: the facts of the
    threshold's three rolled parts, the run-tied hook (what the threshold "knew" of a member) and
    up to three lines on what decided it;
  - the **told picture** (the arbiter's choice, else the challenge plate) filling the page;
  - *The road goes on* at the foot (*Set out again* when untold).

**Why it exists.**
- The bake-off's episode schema gave every episode an `aftermath`: an epilogue, one picture and
  debrief lines.
- The first-playable plan's question 12 added the reveal after the epilogue: the three parts
  face-up, the hook and up to three deciding lines, never a grade. Its purpose is that the player
  learns what the hidden parts were, so recon pays on the next run.
- M3 laid it out as its own spread.
- The book redesign then moved the debrief and the reveal behind Read chips, which leaves one
  paragraph, two lone chips and a large picture. That is the unfinished look.

**Options (the owner decides):**
- **A. A summary of the crossing** (the owner's lean).
  - Left page: the epilogue, then *The crossing*: every Gained and Lost of the three steps as one
    list (History's entry), with who was wounded and who stayed behind.
  - Right page: the told picture, smaller, at the top, and the reveal written out on a wide book
    (still a chip on a narrow one). The debrief stays a chip or goes.
  - Client only, no judge check.
  - It repeats what the step slips just showed, and History repeats it again later.
- **B. Remove it.**
  - Step 3's right page ends with *The road goes on*; the epilogue becomes a short placard under
    step 3's slip.
  - The reveal survives only in a History re-reading, or nowhere.
  - One spread fewer per threshold.
  - It loses the one place the player learns what the hidden parts were. The arbiter still writes
    the aftermath unless the schema drops it, which is a prompt change and a paid check.
- **C. What happened and why.**
  - Like A without the prose: the Gained/Lost summary on the left, the reveal as sentences on the
    right (*It asked…*, *It forbade…*, *It knew…*).
  - The epilogue and the debrief leave the book. A later prompt change can stop the arbiter writing
    them, saving tokens and wait.
  - It drops prose the owner accepted ("Episode prose accepted"), and it gives the strongest
    learning signal.
