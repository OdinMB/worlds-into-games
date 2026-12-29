# Follow-up: the night before the first deploy

Unattended work of 2026-12-29. Nothing was pushed, posted or sent, and no paid call was made.

## Controversial Decisions

- The server now refuses to start when the ntfy address or topic is malformed, instead of starting and losing every alert. A behavior change: a typo there stops the first deploy with a message that names the setting.
- The link preview uses existing art, and the game and the overview share one picture.

## Skipped Items

- `to-decide/` cards for the listings: they can't be submitted before the site is online. The texts wait in the -pm repo's `artifacts/promotion/`.
- Real streaming through Render's rewrite, a real wake-up from sleep, and a live story: only the real deploy can show them.

## User Input Needed

- Sections 1, 2 and 5 of the -pm repo's `references/positioning.md` are an agent's draft and need Odin's yes before anything is written from them.
- Did AI write most of the code? One list requires it, and the README says "much of".

## Suggested Follow-Up Work

In the -pm repo's `backlog/code.md`: the desert's sentences in another world's game, and mistakes in a world's files.

## Mod code and load settings written

none

## Landing Queue

- `OdinMB/worlds-into-games`, branch `fix/before-launch`, base `main`, push only. No pull request case known; remote protection: check at landing. Checked: server 1498 tests with Postgres, harness 512, client 479, lint and build clean; the README and start-message commit came after the server run and changes no server code. status: done
- `OdinMB/worlds-into-games-pm`, branch `main`, push only. status: done
