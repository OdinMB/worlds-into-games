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

Made while building `overview-page-and-audio.md`; 19 to 21 are what a visitor sees, the rest is small and
technical:

19. The overview's list of a world's files names all 14 that Salt Caravan really has; the mockup
    showed fewer. On a phone the list is set at 13px, not 14px, so that it fits.
20. The privacy page says in more detail what Simple Analytics gets: the browser and system versions, the
    window's size, whether a visit looks automated, how long the page was in view and how far it was
    scrolled, two random numbers per page view. That is what its script sends today. It also says what
    our own logs can hold, and how long runs, logs and backups are kept.
21. The ring that shows keyboard focus is dark on the yellow band and plum on the white legal pages,
    where the mockup's mint could not be seen.
22. No music or wind plays on *Opening the book…*, the short wait before a remembered game opens, since
    there is nothing there to switch it off with.
23. A sound that comes too late is dropped, and does not count towards how often a crew member may sound.
24. The popover for the sound settings is `book/ControlsPopover.tsx`; the planned `Controls.tsx` differs
    from `controls.tsx` only in its capital, which Windows cannot keep apart.
25. The small sound that shows how loud the effects are comes when the effects' slider is let go, not the
    music's: the music shows its own level.
26. The visit counter is loaded as `latest.js`, the address Simple Analytics gives. It also offers a
    fixed version with a checksum: that one could not change under us, but would need updating by hand.

Made while building the four changes the owner chose on 2026-12-28 (save before a story, the late Set
out, the upright phone, the donate link):

27. An action waits three minutes for the server to wake, then is given up unsent. That holds for every
    action, not only Set out. Once an action was sent and its answer lost, the page waits for the run
    without an end, as before.
28. The note on a phone held upright reads "This book is wider than it is tall. Turn your phone sideways,
    and it opens whole.", with the ticket "Keep it upright". It shows on touch screens held upright up to
    612px wide, not in a narrow window on a desktop. Put away, it comes back after a reload.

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

From `overview-page-and-audio.md`, in force and reviewed by no person either:

- **ADR-0056** · The site is four HTML entries of one Vite build, and only the game's entry loads React.
  The overview and the legal pages open fast and work without scripts, the game lives at `/play/`, and an
  unknown address is a 404. Review optional.
- **ADR-0057** · The game's sound is one Web Audio player that loops wrapped mp3 buffers and drops what
  it cannot play in time. Music has no gap in any browser, nothing is downloaded before sound may play,
  and a sound that is refused or late is left out silently. Review optional.
- **ADR-0058** · What the player does sounds where it happens; what comes to lie open sounds once its page
  has landed. A gain or loss sounds when one sees its card, once per telling, and never on re-reading.
  Review optional.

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
- Simple Analytics' and Render's own statements on the privacy page (no stored IP address, data kept in the
  EU, 14 days of logs, 7 days of backups) come from their documentation, read 2026-12-28; nobody here can
  check them.
- A "Donate $5" link to Ko-fi in the site's footer: yes or no. Left out for now.
- The repository must be public by launch: the AGPL and the footer promise the source.

## DB Migrations

- None by hand. The live server makes the new table `alerts` itself at its first start with a topic
  set, as it does `runs`.

## Implementation Issues

- Final check by the coordinating session, on the built site with placeholder stories: overview, crew
  pick, one encounter to its end, Settings, legal pages, at 1280x800, 844x390 and 390x844. No script
  errors, no request to another host, no cookie, no audio before the first click, sound settings kept
  over a reload, an unknown address is a 404.
- On a phone held upright the game's tab row does not fit: History runs off the left edge and *Rites &
  Customs* is cut off. Whether that is older than this work was not checked. Held sideways it fits.

## Suggested Follow-Up Work

- **Done, found to be real:** after a lost story, the next Set out at the same threshold kept the old
  reading place, so its first beats showed without a tap and went unannounced to screen readers. A test
  reproduced it, and it is fixed in a commit of its own (`client/src/episode/liveTelling.ts`).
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
- From the code review of `overview-page-and-audio.md`, none needed for release:
  - The overview's headings skip a level in places (a third-level heading before any second-level one),
    as in the mockup. Someone who jumps from heading to heading hears an odd order.
  - On a phone, the privacy page's table loses its column heads.
  - `LANGSMITH_API_KEY` and `LANGSMITH_PROJECT` in `render.yaml` do nothing while tracing is fixed off;
    Render still asks for the key. Leave it empty there, or remove both.
  - Two tabs open at once each remember their own sound settings, and the one changed last wins.
  - Two earlier decisions fail the log's format check: ADR-0045 (a theme that does not exist) and ADR-0050
    (a title 12 characters too long).
  - A few colours of the overview are written out more than once in `overview.css`.
- A laptop that sleeps in the middle of a story leaves the page stuck until it is reloaded: the telling's
  stream has died, and nothing notices.
- From building the four changes of 2026-12-28, none needed for release:
  - On a phone kept upright, more than the tabs is cut: "Who steps forward?" in the niches, the left page's
    foot, and at the run's end the right-hand list, which runs up to 17px past the screen's right edge.
  - After the note on an upright phone is put away by keyboard, the focus is on no element; the next Tab
    goes to the first tab of the book.
  - ADR-0050 says that every request waits until the server answers. For an action that wait now ends after
    three minutes; a short entry of its own could say so.
  - No test holds the save before a story to the run's hold (ADR-0047) by itself: the code does it, and the
    tests of two actions at once stop at the load.

## Showing the run

For `overview-page-and-audio.md`: `npm run dev -- rehearsal`, then `http://localhost:5173/` for the
overview (its footer leads to both legal pages) and `http://localhost:5173/play/` for the game. With
headphones: pick five, set out, choose who steps forward, read one encounter to its end, and leaf through
the tabs. The sound settings are behind the gear. Rehearsal stories are placeholder text and cost nothing;
gains and losses in them are real enough to hear their sounds.

## Landing Queue

- `OdinMB/narrative-rogue`, branch `feat/engine-site-and-sound`, base `main`: push only, as the rules
  shown in the session ask for no pull request; remote protection: check at landing. It holds
  `separate-world-from-engine.md` and `overview-page-and-audio.md`, both done.
  Folder: `.`. Needs `main` pushed first: 9 commits. Status: ready to land.
