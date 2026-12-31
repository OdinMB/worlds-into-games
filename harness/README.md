# Harness: simulated runthroughs

Development tooling only: nothing here is installed, built, deployed or imported by the game. It
runs on the server's venv and adds no dependency.

## simulate.py

Bots play whole roads through the game's own HTTP API, in-process (no port is opened), and the
run reports how the roads went. `simulate.py` launches and guards the run; `roads.py` plays the
roads, `bot.py` decides what each bot does, `promises.py` checks the game's promises on the
answers, and `report.py` writes the report and the episodes.

```
server/venv/bin/python -B harness/simulate.py --out <new or empty folder outside the repo> [options]
```

| Option | Varies | Default |
|---|---|---|
| `--world salt_caravan\|long_weekend` | whose roads are played: any folder of `worlds/` | salt_caravan |
| `--runs N` | how many roads, played one after another | 20 |
| `--seed S` | the first road's seed; road *i* uses S + *i*, so a road replays exactly | 1 |
| `--player random\|bold\|cautious\|mixed` | how the bot plays each resting place and fills each Set out (`bot.py`); `mixed` draws one per road | mixed |
| `--crew pick\|randomize` | the bot picks the starting five, or asks the game to draw them | pick |
| `--judge rehearsal\|haiku` | who tells the encounters: the game's canned rehearsal judge (instant), or Claude Haiku through the Claude Code CLI (about a minute an encounter) | rehearsal |
| `--episodes K` | how many roads to keep as a reader reads them, in `episodes/` | 1 |
| `--timeout SECONDS` | when the whole run is stopped | 600 |
| `--guard-only` | check the guard (and start the relay), then stop | |
| `--guard-test env\|target\|target-loopback\|network` | plant one breach; the run must exit 2 | |

It writes only under `--out`: `report.json`, `summary.md`, `episodes/`, the runs' files in
`runs/`, and a temporary home. Exit 0 when nothing broke, 1 when the report lists violations
(a told story without three steps, a step without a beat, a run that did not move on or got
stuck, a recon that revealed nothing new, a visit to a resting place with more than three
actions taken, any spend), 2 when the guard refused, 124 at the timeout.

Before each threshold's first Set out the bot plays what comes before it. At an open resting
place (before thresholds 4 and 7 of the 8-road) each style takes up to three of the place's
actions: `cautious` tends, then takes recon; `bold` takes recon, then learns, then trades;
`random` takes any offered, how many drawn. The game lets the player pick what pays for an action
that costs an item; the bot's own rule is the first spare, else the item of the first walker in
crew order who holds one, named as the payer, and it passes the action over once nothing is
held. A run starts with no spares, so until an encounter or a trade adds some, an action is paid
from a crew member's hand. A tend of one names a wounded walker and their wound, a learn a rite or custom the crew
do not know. Then `bold` fills empty hands from the
spares and `random` exchanges by chance. Every style swears only the rites and customs the run
says the crew know, and sends no item forward twice (a member whose item one already forward
carries goes without it, as the game requires). After an untold threshold none of this is played again; what was taken
stands. The summary's `Resting places` line counts the actions the game took by kind, the items
paid for them and gained by trades, the exchanges, and the problems of the requests it refused.

What it shows: whether the loop carries a crew from the first threshold to the end, where and
how runs end, gains and losses per threshold, what the resting places did, refused Set outs,
untold and retold thresholds.
What it can't: the rehearsal judge picks outcomes at random among each encounter's legal ones
and never a grave one, so its numbers say nothing about balance; Haiku's say a little, and
nothing about the real arbiter. The live OpenAI route is not offered.

## The guard (guard.py)

The launcher starts the game in a child process with an environment built from nothing: `PATH`,
a temporary home under `--out`, dotenv loading off, the proxies on a closed loopback port, and the
fixtures `ENVIRONMENT`, `LOG_LEVEL` and `ARBITER`. Before anything plays, the child checks that
its environment holds nothing else, that no variable `server/env.example` names has a value of its
own, that no model base URL is set and no OpenAI key, and then installs an audit hook that refuses
every name lookup and connection off the machine or to a loopback port it did not open. It then
prints `hermetic-guard: ok`.

Under `--judge haiku` the game stays sealed; its Claude CLI command is `relay_client.py`, which
hands each call to the launcher over a loopback port the launcher picked (printed as
`simulate: Haiku judge relay on 127.0.0.1 port N`). The launcher checks the call is the game's
headless, tool-less `claude -p --model haiku` with its prompt under `--out`, and runs the real CLI
with the session's environment minus tokens for other services (`relay.py`).

## Tests

```
server/venv/bin/pytest harness/tests     # Windows: server/venv/Scripts/
server/venv/bin/ruff check harness
```
