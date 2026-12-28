# Backlog

Open work only, none of it needed for release. Delete an item once it is finished. Found while building
the hosting, the engine split, the overview page and the sound (2026-12-28). What the launch needs is in
`launch-checklist.md`.

## Players

- **A laptop that sleeps in the middle of a story leaves the page stuck** until it is reloaded: the
  telling's stream has died, and nothing notices. The server could send a comment every 15 to 20 seconds,
  and the client read the run again after a long silence or on coming back to the page. Decide after the
  first deploy shows how Render's rewrite treats streams (the owner's choice, 2026-12-28).
- **On a phone kept upright more than the tabs is cut:** "Who steps forward?" in the niches, the left
  page's foot, and at the run's end the right-hand list, up to 17px past the screen's edge.
- After the upright note is put away by keyboard, the focus is on no element; the next Tab goes to the
  book's first tab.
- A Set out whose answer was lost, and whose telling finished before the page could look, shows the next
  threshold without the story, which is then readable in History only.
- Two tabs on one run after a telling lost to a restart can splice two stories on the older tab's page,
  since a new telling counts its events from 1 again. An id per telling would settle it. Rare.
- Two tabs open at once each remember their own sound settings, and the one changed last wins.
- The overview's headings skip a level in places, which sounds odd to someone who jumps from heading to
  heading.
- On a phone, the privacy page's table loses its column heads.

## Server

- Told stories stay in the server's memory until it restarts, the last one of every run. Nothing on a
  server that sleeps often; on one kept awake it grows. Keep only the latest few hundred.
- A database connection that goes silent without closing can block one run's requests past the 10 seconds;
  a network timeout on the connection (Linux only) would end it. A request cancelled twice during its save
  lets go of its run early. Both rare.
- With the database down at a restart, closing can take longer than Render's 30 seconds. No saved run is
  lost.
- `NTFY_URL` is taken as it is. A value without `https://`, or with the topic in it, would lose every alert
  or show raw data in the message; the server could refuse to start on one.
- `OPENAI_API_KEY` is not trimmed as the ntfy values are. A key pasted with a line end fails every call,
  and the error in the log may quote it.
- An alert that ntfy accepts too slowly is sent a second time and can arrive twice.
- The log names the database's host, port and login when a connection fails, never the password. Accept it
  or shorten it.

## Another setting

- "The caravan" in two descriptions of the AI's answer format (`TurnJudgement.target`, `Beat.actor` in
  `arbiter/episode.py`) becomes "the crew as a whole" at the next prompt change that a paid test run
  measures anyway.
- The check for things nobody carries knows only regular plurals and "knives". A new world that lists
  "staff" or "loaf" would let "staves" or "loaves" through.

## Upkeep

- `LANGSMITH_API_KEY` and `LANGSMITH_PROJECT` in `render.yaml` do nothing while tracing is fixed off:
  remove both, or keep them for a day when it is wanted.
- No test holds the save before a story to the run's hold (ADR-0047); the code does it.
- No test guard refuses every outside connection; each test keeps to itself by its own care.
- ADR-0045 (a theme that does not exist) and ADR-0050 (a title 12 characters too long) fail the log's
  format check. ADR-0050 also says that every request waits until the server answers; an action's wait now
  ends after three minutes, which an entry of its own could say.
- A few colours of the overview are written out more than once in `overview.css`.
