# Follow-up: the overnight build of 2026-12-28

The owner's word (2026-12-28, going to bed): "Make sensible choices, build everything overnight, and
ask for confirmation when I return." So the choices below are the AI's, not yet confirmed by him.
Nothing is pushed.

Order: `host-on-free-render.md` (its own follow-up file: `2026-12-28_build-followup.md`), then
`separate-world-from-engine.md`, then `overview-page-and-audio.md`, the last two on a local branch.

## Controversial Decisions

From `overview-page-and-audio.md`, for the owner to confirm:

1. Sound is on by default and starts at the first click or key press in the game; music at 6 of 10,
   effects at 8 of 10.
2. The wind plays quietly under both tracks and is switched with the music. Its level is a guess.
3. Lively track: crew pick, Challenge, The End. Quiet track: encounters, re-reading, resting places.
4. A crew member's sound plays at most once in 3 minutes, any two at least 10 seconds apart.
5. Re-reading from History has page turns and quiet music, but no consequence sounds.
6. The play buttons read "Back to your caravan" when this browser has a run.
7. A gear appears on the crew pick and at the run's end. Settings and the gear link to "About this
   experiment", "Legal notice" and "Privacy".
8. The privacy page's words change in three places: a third browser entry for the sound settings,
   alerts when someone starts a game, and visits not counted when the browser asks not to be tracked.
9. LangSmith tracing is fixed to off in production.

From `separate-world-from-engine.md`, for the owner to confirm:

10. All alerts are silent on the phone, failures included, since visitors can set them off.
    Alternative: a sound when stories keep failing, which can also come at night.
11. The first 10 started runs ping one by one, then round totals and at most one updating count an
    hour, 24 pushes a day at most. Failures: from the second failed story in a row, and when the store
    is full, each at most once in 24 hours.
12. Alerts have no switches: removing the topic on Render turns them all off, and the owner's own runs
    count too. Alternative: an admin page with a login.
13. Crew size, the eight thresholds, the slots and the kinds of challenge belong to the engine; a new
    setting cannot change them without code.
14. Two descriptions in the AI's answer format still say "the caravan", since changing them changes
    Salt Caravan's own instructions. May they become "the crew as a whole" at the next paid test run?

Made while building `separate-world-from-engine.md`, small and technical:

15. The setting's readers have a module of their own, `content/reading.py`, beside the planned
    `setting.py` and `problems.py`.
16. A telling whose end cannot be shown at all, `told` or `untold`, is logged and counts as a failed
    story too; before, its error only reached the event loop's own log.
17. In the server's log, a line at each start says in which setting the game is played, and one says
    when nobody is alerted.
18. A database connection that goes silent is dropped after about 10 seconds, for saved runs as well
    as for alerts. Before, a call on one could hang for many minutes. Set, not tried against a real
    outage.

## Decisions to Review

From `separate-world-from-engine.md`; each is in force, and none has been reviewed by a person:

- **ADR-0052** · A setting is one folder chosen by name, and its texts go into fixed places of the
  engine's prompt. A new world is written as text files without touching code, and it cannot remove a
  rule the server enforces. Review optional.
- **ADR-0053** · An encounter carries its setting, so its prompt, its repair and its grading always
  read the same one. A story can never be judged by the rules of another world. Review optional.
- **ADR-0054** · Owner alerts go to ntfy from one entry point, throttled by one Postgres row per kind,
  without a settings page. Three kinds of silent message with fixed words and counts, at most 26 a
  day, only from the live server; a message that fails to go out is lost. Review optional.

## Skipped Items

## User Input Needed

- By ear, before release: loop seams, balance of music and effects, the wind, how often sounds come,
  and an iPhone (its silent switch mutes the game).
- OpenAI's agreement and its 30-day retention, which the privacy page states, can only be checked in
  the owner's account.
- Mail to the contact address on the legal pages must reach him.
- The site's public hostname: the Simple Analytics credit in the footer must carry it.
- ntfy: create the topic and token, set up the apps, and enter both on Render:
  1. Use the Supporter account (until 2027-12-12).
  2. Make up the topic: `narrative-rogue-` plus about 20 random letters and digits. It need not be
     one of the three reserved ones.
  3. In ntfy.sh/app, open Account, then Access tokens, and create a token.
  4. On the phone: install the ntfy app; under Settings, then Manage users, log in to
     `https://ntfy.sh`; subscribe to the topic; on Android, also allow unrestricted battery use or
     turn on instant delivery for the subscription.
  5. On the desktop: open ntfy.sh/app in Chrome or Edge, log in, subscribe to the topic, allow
     notifications and install it as an app.
  6. Set `NTFY_TOPIC` and `NTFY_TOKEN` on Render, on the backend's Environment page.
  7. After the deploy, start a run: "A run was started" arrives without a sound.
- A free slot in Simple Analytics (five sites on the free plan), and adding the site there.
- A "Donate $5" link to Ko-fi in the site's footer: yes or no. Left out for now.
- The repository must be public by launch: the AGPL and the footer promise the source.

## DB Migrations

- None by hand. The live server makes the new table `alerts` itself at its first start with a topic
  set, as it does `runs`.

## Implementation Issues

## Suggested Follow-Up Work

- Possible bug, read in the code and not reproduced: after a lost story, the next Set out at the same
  threshold may keep the old reading place, so its first beats show without a tap and go unannounced
  to screen readers (`client/src/episode/useReader.ts`).
- "The caravan" in two descriptions of the AI's answer format (`TurnJudgement.target`, `Beat.actor` in
  `arbiter/episode.py`) becomes "the crew as a whole" at the next prompt change that a paid test run
  measures anyway (question 14 above).
- `server/boiler` is an empty file that nothing uses, committed before this work: delete it.
- From the code review of `separate-world-from-engine.md`, none needed for release:
  - `NTFY_URL` is taken as it is. A value without `https://`, or with the topic in it, would lose
    every alert or show raw data in the message; the server could refuse to start on one.
  - `OPENAI_API_KEY` is not trimmed as the ntfy values are. A key pasted with a line end fails every
    call, and the error in the log may quote it.
  - An alert that ntfy accepts too slowly is sent a second time and can arrive twice.
  - With the database down at a restart, closing can take longer than Render's 30 seconds. No saved
    run is lost.
  - No test guard refuses every outside connection; each test keeps to itself by its own care.
  - The check for things nobody carries knows only regular plurals and "knives". A new world that
    lists "staff" or "loaf" would let "staves" or "loaves" through.

## Showing the run

## Landing Queue

- `OdinMB/narrative-rogue`, branch `feat/engine-site-and-sound`, base `main`: push only, as the rules
  shown in the session ask for no pull request; remote protection: check at landing. It holds
  `separate-world-from-engine.md`, and `overview-page-and-audio.md` is built on it next.
  Folder: `.`. Needs `main` pushed first: 9 commits. Status: in progress until the second plan is
  done.
