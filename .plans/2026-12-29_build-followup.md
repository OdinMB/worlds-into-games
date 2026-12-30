# Follow-up: complete worlds

Plan: `.plans/complete-worlds.md`. Branch: `feat/complete-worlds`.

## Controversial Decisions

- Milestone 3: `colours` in `client.json` holds only what a world sets, not the ten defaults. The palette
  then stands once, in `client/src/index.css`, and the client can tell whether a world has its own.
- Milestone 3: a key left empty in `book.yaml` counts as left out, but an empty colour is refused, since
  that is what `sand: #efddbc` without quotes reads as.
- Milestone 3: an `example.yaml` naming a stance the world lacks now stops the server's start, as the plan
  says. Behavior change for whoever has such a world.

- Milestone 4: a resting place without a picture shows the drawn table with a lamp, no longer the world's
  camp, as the plan's table says. Salt Caravan has all six, so nothing changes there.
- Milestone 5: a loop's `level` is gone instead of moving to `book.yaml`: it was 1 for all three, and an
  author sets the loudness in the file.
- Milestone 5: where a world has only one of the two tracks, the other's pages are silent (but for the
  background) instead of keeping the one it has.
- After milestone 5: an encounter's sound waits as long as the world's own Set out sound lasts, no longer a
  fixed 2.8 s. **Behavior change:** Salt Caravan's file lasts 2.82 s, so its encounters sound 0.02 s later.
- Milestone 7: the site's `og.jpg` and icons now exist twice, as the plan says, for the overview and in Salt
  Caravan's `pictures/`. No test compares them; `.context/development.md` (the picture) and the style
  skill's table (the icons) name both places.

- Milestone 10: `check` and the server's start word a mistake for a writer ("is missing", "must be a text; put
  quotes around it") instead of in Pydantic's words. **Behavior change** for whoever reads the server's log.
- Milestone 10: `new` also refuses the names Windows keeps for devices (`con`, `nul`), and `check` does not
  ask for `icon.ico` and `icon-touch.png`, which only old browsers and an Apple home screen use.

- Milestone 11: `npm run dev` starts the server again itself, instead of uvicorn's `--reload` as the plan
  says. On a console of its own, uvicorn's reload took 25 seconds and then never came back; the remedy
  milestone 1 proved depends on what else shares the terminal. Without it a server that can't start also
  ends by itself, so nothing has to guess that from its log.
- Milestone 11: with no world named, the server gets an empty `SETTING`, which counts as none on both sides
  and keeps one in `server/.env` from being read. **Behavior change**, as the plan says.
- Milestone 11: while the server starts again, `npm run dev` leaves out what Vite prints for each question of
  the page that nobody answers.

- Two games, A: a run asked for in a world the server lacks is logged as a warning, with that name cut to 40
  characters, so that a wrong deploy shows.
- Two games, A and B: tests were written by the implementer itself instead of a test agent, and two reviewers
  read each milestone, not three.
- Milestone 9: the heist's texts were corrected in six places: the brass plate of the vault has the banker's name
  on it, as one of its hooks says; the foreman gives a cleaner's pass, which is what the item is, and no longer
  the late driver's; the warden "has begun to write", since the pen has stopped; the bank's cooling "cannot keep
  up" instead of being off, since the vault's cold pipes cool the bank; "the crew have not seen" the other
  thieves, since half the bank has; and a comment in `book.yaml` about `host` and `loops`.
- Live test runs of the heist, 2026-12-30: two roads by the coordinator, 14 encounters, 2.2 US cents, every
  ruling in line with the hidden parts. Changed in the texts: a machine wants an act, and good manners are
  that act where the threshold says so; the foreman takes any readable name, true or not, and wants a
  harmless reason for the late driver, no longer a name; the warden's own half-written ticket may be stamped
  (a member with the stamp had failed for want of paper). Left as they are: two customs that clash, since a
  threshold takes only one, and whom Kaia greets, which the judge settled sensibly.
- Milestone 9: the client's two sets of tests stand in a `vitest.config.ts` of their own, not in
  `vite.config.ts` as the plan says.
- Milestone 12: the README's install lines come first now ("Run it"), and "Build another world" builds on them.

- Two games, B: `npm run dev -- rehearsal salt_caravan` now shows the game alone, without the overview.
  **Behavior change**, as ADR-0065 says; without a world the overview is there as before.

- The heist's look, milestone 2: `size-adjust` is 90% for Spectral, 85% for its italic (the mock-up's 90% made
  it up to 7% wider than IM Fell) and 98% for Staatliches. Titles are 3.4bu, 13% larger than in the paper look and
  not the mock-up's 4bu, at which several would run longer than today.
- The heist's look, milestone 2: Vitest read every stylesheet as empty, so `promises.test.ts` had never looked
  into one for another host or for the address. It does now (`vitest.config.ts`), and finds nothing.
- The heist's look, milestone 4: a lit lantern's light is a flat disc smaller than the paper look's glow, since
  the plan names no size and two at the old one would run together. The dashed rule beside a part's label on the
  Crew page is sand, as its brown would vanish on midnight. An action not to be had fades to .75, not .55, so
  that its reason can be read.
- The heist's look: three of the plan's shades of paper (`--paper-light`, `--paper-card`, `--paper-empty`) are not
  set, since the poster paints each of those papers itself and nothing read them.
- The heist's look, milestone 5, first round: the poster has no moon of its own over a camp, against the plan,
  since the pictures bring one. On the compact crew pick a trade's word of 53px fits its tag at 667x325 and one
  of 61 at 844x390; a longer one breaks, with a hyphen where the browser knows `hyphenate-limit-chars`. No test
  holds these fits: they were reckoned from the styles and the font's widths.
- The heist's look: tests were written by the implementer itself, and two reviewers read all four milestones
  together, before the last commit.

## Decisions to Review

ADR-0059, ADR-0060, ADR-0061, ADR-0063, ADR-0064 and ADR-0065 name Odin Mühlenbein from the plans'
confirmation lines. These two name only the agent:

- ADR-0066, "A look of the book ships with the client, a world picks it by name, and a build holds only that
  one": a world writes `look: poster` or nothing, and an author who wants a third look needs code. From
  `.plans/completed/2026-12-30_a-worlds-own-look.md`. Review optional.
- ADR-0067, "Words take their colour from the paper they lie on, through inherited variables": a page added later
  can be read in every look by itself, and a test holds the poster's words to 4.5 to 1. From the same plan. Review
  optional.
- ADR-0068, "A world names its rites and customs once, and the judge's answer form is worded per world": the owner
  chose the names and that prompts follow them; where they are written and the form per world are the agent's.
  Review optional.
- ADR-0069, "The client's hand-kept types are held to sample answers the server's tests write and commit": a
  second generated file is committed. From the survey of 2026-12-30. Review optional.
- ADR-0070, "Only the 200 telling feeds that closed last are kept for a page that reloads": a much later reload
  shows the run, not the story's telling. From the same survey. Review optional.

- ADR-0071, "A kept story is one self-contained HTML file made in the player's browser": saved whole or not at
  all, without what recon found and without the run's id; the server hosts nothing. From
  `.plans/completed/2026-12-30_keep-the-story.md`; the choices around it are in `concept/decisions.md`, "Keep the
  story". Review optional.

## Records to Refresh

## Skipped Items

- Screenshots of milestone 1's baseline: the agent had no browser. The recipe is in the baseline's
  `README.txt`, the commit is `b949b59`.

## User Input Needed

- `main` has no `.github/workflows/checks.yml` yet: the owner agreed to it, but the permission prompt for the file
  went unanswered. It is the rebuild branch's file, unchanged. The matching line in `.context/deployment.md` waits
  uncommitted in the worktree `.claude/worktrees/main-checks`.
- Try *Keep the story* once on a real iPhone and an Android phone.

- The heist's look (`concept/decisions.md`, "The heist's own look"): is it right that any world may pick the poster,
  that full beams are on the Challenge only, and that its red and teal are a shade darker than in the picture?

## Implementation Issues

- Two commands were refused by the permission check without a reason, and neither was tried another way:
  one that would have deleted and redrawn the baseline's pages (only the redrawing was then run), and one
  that marks new files for a diff handed to the reviewers (they read the files instead).

## Suggested Follow-Up Work

- Keep the story, smaller: a browser that garbles canvas reads against tracking (Tor, Firefox with
  `resistFingerprinting`) saves noise as pictures and says it saved them; a third look without `faces` builds, and
  then every saving fails; a font or picture that hangs has no time limit; the halo's numbers stand in both
  `end/embed.ts` and `book/Book.tsx`. *Begin a new run* offers no keeping of the run it ends.

- What the survey of 2026-12-30 found and left open: the "Status" section of `.plans/2026-12-30_survey.md`.
- `LearnLineView.learned` allows null, though the server never sends it. The last lines of
  `retry_with_backoff` cannot be reached. A provider error inside a stream reports no usage, so what a failed
  try costs is counted nowhere.

- Smaller slips in the heist's texts, left as they are: "nobody at the bank reads anything" (`world.md`), but the
  guards read the night book, which its card says a guard wrote and two thresholds say otherwise; the lift was
  told eight and its passengers not, but its plate says so; the clipboard, the mouth organ and the guards' room
  are each described in ways that don't quite agree; the warden's boots can be full of water and make no sound;
  the vault's thieves came "two nights ago", which on a Friday is before the weekend.
- `client/world/build.test.ts` can't stop a build that hangs, since `build.mjs` waits for it without a limit.
- The `picture` of a challenge, a threshold ahead, a resting place, a History entry and an aftermath still
  goes to the client, which reads none of them. Drop them from the server's views and `types.ts` together.
- Listen to a loop the player has made seamless (ADR-0063), on the first world that has music without
  `seconds`: it is measured, not heard.
- `client/world/plugin.ts`: move the filling of the game's page (marker, `data-own-colours`, file names) into a
  pure function in `head.ts`, which `promises.test.ts` can then call instead of filling the marker itself.
- `npm run world -- check` says that a shared link's picture needs a `host` in `book.yaml`. For a game of the
  owner's site that isn't so: the site's host counts.
- The first page of a game alone (`client/world/around.ts`) has no link preview, so a link to the bare
  address shows none; the game's own address has it.
- `npm run dev` with a world still serves `/imprint/` and `/privacy/` to whoever types them, since Vite finds
  the files; a build has neither.
- `worlds/site.json` saved with a byte order mark is read by the server and may stop the client's build.
- A run stored in development under another `SETTING` before runs named their world counts as Salt
  Caravan's, and answers 409, as the plan says. Delete it in `server/runs/`.
- An encounter's sound waits as long as the world's Set out sound lasts, so a very long `set-out.mp3` (20 s)
  would let it sound pages later. `check` and `prompts` ask for 2 to 3 seconds; cap the wait if that isn't enough.
- The browser's bar follows `sand` alone, as the plan says; a world that sets only `kraft` gets a page in
  another colour than its bar.
- Try `npm run dev` once on macOS or Linux: start, a saved text, Ctrl+C. It was only tried on Windows.
- An author writes each id twice, as `id` and in `picture.id`. Deriving the second from the first would save
  a mistake that `check` now has to point out; it changes every content file and its hash.
- `check` looks for pictures and sounds only in `pictures/` and `sounds/`: one put beside those folders is
  told as missing, not as misplaced.
- The road's last stop is still called `city` in the client's code (`book/road.ts`, `RoadBand.tsx`,
  `.rd-city`).
- `ahead_used_up` and `rehearsal_epilogue` are the server's sentences and reach the client's file unused.
- A world's folder that is a symbolic link works on the server and not in the client
  (`client/world/plugin.ts`).
- The heist's look, to judge in the browser (milestone 5): an empty rite or custom slot shows the same waiting
  figure as an empty crew slot (`.prep-card .hole i + i + i{ display:none; }` would take it out); an item close
  up in a beat lies on a trapezoid, not a round pool (`outlines.ts`, `pool`); on the Crew page the beam is wider
  than the figure and passes under the end of its focus ring.
- The heist's look, smaller: the beam behind a figure is written twice in `looks/poster/spreads.css`; the rule-order test in
  `client/world/build.test.ts` holds only while a game has one stylesheet; the template's `book.yaml` explains the
  ten colours by their role in the paper look only; the heads of `book.css` and `index.css` still call
  themselves the book's whole look.
- The live judge has not replayed the heist's four texts changed after the live test runs, and nobody has heard
  its levelled sounds in the running game.
- A beat told by nobody in particular has the speaker "crew", in lower case, on the page, in every world.
- ADR-0045 (an unknown theme) and ADR-0050 (a title over 120 characters) do not validate against the
  handbook's schema. Both are older than this branch.

## Mod code and load settings written

none

## Landing Queue

- `OdinMB/worlds-into-games`, branch `feat/complete-worlds`, base `main`, push only, after the owner's
  first deploy. Remote protection: check at landing. Status: in progress.
