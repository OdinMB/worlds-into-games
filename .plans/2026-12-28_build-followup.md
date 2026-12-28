# Follow-up: hosting on Render's free plan (2026-12-28)

Plan: `.plans/completed/2026-12-28_host-on-free-render.md`

## Controversial Decisions

- **A page behind the run cannot set out.** Beyond the plan: Set out now says which threshold the
  page shows, and the server refuses it if the run has gone on. Found in review, and reproduced:
  a second tab, or a page that never heard its Set out was taken, had its loadout told and paid for
  at the next threshold, unseen.
- **The crew is locked while the five are sent.** Beyond the plan: with a sleeping server that wait
  can take a minute, and a swap made meanwhile was silently ignored. The note then reads *The
  caravan is slow to stir. This can take a minute.*
- **The storage ceiling is 5,000 runs**, about 100 MB, from a measurement (ADR-0046).
- **A told story is saved a second time when the first save fails**, before the player is told that
  nothing happened. Beyond the plan; a dropped database connection would otherwise discard a story
  already read and paid for.
- **The server's log no longer prints variable values in error reports.** They could have held the
  database password or the OpenAI key. The price: an error in the log says where, not with what.
- **A database password with a bare `%`, `@` or `/` is refused at the start**, since the database
  library would otherwise print a piece of it. A password of letters and digits avoids this.

## Decisions to Review

- **ADR-0051** · Set out names the threshold the page shows, and the server refuses it when the run
  has gone on. Choice: pressing Set out on an outdated page tells nothing and shows the run as it
  now stands. Plan: `host-on-free-render`. Review optional.

## Records to Refresh

None: the repository keeps no records of the kind Legal and Integrity rely on. The stored data
changed (runs in Postgres, no personal data), which `CLAUDE.md` and `.context/deployment.md` say.

## Skipped Items

- The crew pick's lock and note while the five are sent, added after the visual check, were tested
  but not looked at in a browser again.

## User Input Needed

- The database's data sensitivity, in the owner's words, for `.context/deployment.md` (the agent
  proposes "no personal data").

## DB Migrations

None for an agent. Before the first deploy the owner creates the database and its login by the
`side-project-render` skill (`references/shared-postgres.md`), with a connection limit of 10, and
types its address into Render as `DATABASE_URL`. The server makes its schema and table on its first
start.

## Implementation Issues

None open.

## Suggested Follow-Up Work

- **Set out while the database can be read but not written** (a full disk on the shared instance):
  each press pays for a telling that cannot be saved, and the cap per run never counts it; only the
  cap in OpenAI's dashboard holds. Saving the run once before the telling starts would stop it, for
  one more save per threshold. Worth doing before many people play.
- **Told stories stay in the server's memory** until it restarts, the last one of every run. Nothing
  on a server that sleeps often; on one kept awake by many players it grows. Keeping only the
  latest few hundred would settle it.
- **An action waits for the server without an end.** Set out pressed offline is sent when the
  network returns, perhaps hours later, and paid for with nobody reading. A limit of a few minutes
  would settle it.
- **A telling's stream that dies without closing** (a laptop that slept, a changed network) leaves
  the page still until a reload. The server could send a comment every 15 to 20 seconds, and the
  client read the run again after a long silence or on coming back to the page. Cheap; worth
  deciding after the first deploy shows how Render's rewrite treats streams.
- **A Set out whose answer was lost**, and whose telling finished before the page could look, shows
  the next threshold without the story, which is then readable in History only.
- **Two tabs on one run after a telling lost to a restart** can splice two stories on the older
  tab's page: following again skips by event number, and a new telling counts from 1 again. Giving
  each telling an id would settle it. Rare, and only the words on that page are affected.
- **A database connection that goes silent** without closing can still block one run's requests past
  the 10 seconds; a network timeout on the connection (Linux only) would end it. A request cancelled
  twice during its save lets go of its run early. Both rare.
- The log names the database's host, port and login when a connection fails, never the password.
  Accept it or shorten it.

## Mod code and load settings written

None.

## Landing Queue

- repo: `OdinMB/narrative-rogue` · branch: `main` · base: `main` · push only · status: done
  - No rule asks for a pull request: the index shows neither REPO-004 nor REPO-006. Remote
    protection: check at landing.
  - The range holds two commits that are not this run's: `28759f2` (licence) and `59b5ca9` (Ko-fi).
  - Nothing is deployed yet, so the push deploys nothing until the blueprint is created.
