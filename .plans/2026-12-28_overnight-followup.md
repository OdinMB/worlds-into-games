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

## Decisions to Review

## Skipped Items

## User Input Needed

- By ear, before release: loop seams, balance of music and effects, the wind, how often sounds come,
  and an iPhone (its silent switch mutes the game).
- OpenAI's agreement and its 30-day retention, which the privacy page states, can only be checked in
  the owner's account.
- Mail to the contact address on the legal pages must reach him.
- The site's public hostname: the Simple Analytics credit in the footer must carry it.
- ntfy: create the topic and token, set up the apps, and enter both on Render.
- A free slot in Simple Analytics (five sites on the free plan), and adding the site there.
- A "Donate $5" link to Ko-fi in the site's footer: yes or no. Left out for now.
- The repository must be public by launch: the AGPL and the footer promise the source.

## DB Migrations

## Implementation Issues

## Suggested Follow-Up Work

- Possible bug, read in the code and not reproduced: after a lost story, the next Set out at the same
  threshold may keep the old reading place, so its first beats show without a tap and go unannounced
  to screen readers (`client/src/episode/useReader.ts`).

## Showing the run

## Landing Queue
