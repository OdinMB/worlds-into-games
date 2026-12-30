# Worlds into Games

For worldbuilders and storytellers: you write people, places and stakes in plain sentences, and an
AI judges what happens and tells it as a story, in place of the stats, rules and code that usually
settle a game's outcomes. The idea isn't new; this is one exploration of it.

Two small browser roguelikes try it out. In Salt Caravan you lead a salt caravan's crew across a desert;
in The Long Weekend, a crew of likeable thieves through a bank. You choose who steps forward at each
threshold, how they behave and what they carry, and a language model decides the outcome from the whole
situation. The game itself enforces the limits on harm.

**Status:** a solo hobby project in development.

## Run it

You need [Git](https://git-scm.com), [Python](https://www.python.org/downloads/) 3.12 or newer and
[Node](https://nodejs.org) 22. It is developed on Windows; the macOS and Linux commands below have not been
tried yet.

Windows, in PowerShell:

```
git clone https://github.com/OdinMB/worlds-into-games.git
cd worlds-into-games
python -m venv server/venv
server/venv/Scripts/python -m pip install -r server/requirements-dev.txt
server/venv/Scripts/python -m pip install --no-deps -e server
npm run client:install
```

If PowerShell says that running scripts is disabled, type `npm.cmd` in place of `npm`, here and below.

macOS and Linux:

```
git clone https://github.com/OdinMB/worlds-into-games.git
cd worlds-into-games
python3 -m venv server/venv
server/venv/bin/python -m pip install -r server/requirements-dev.txt
server/venv/bin/python -m pip install --no-deps -e server
npm run client:install
```

Every command from here on is the same on all three, typed in the `worlds-into-games` folder:

```
npm run dev -- rehearsal
```

Then open <http://localhost:5173/play/>. `rehearsal` tells placeholder stories, needs no key and costs
nothing. Ctrl+C stops the game.

**Live stories** need an OpenAI API key and cost money: one to two US cents for a whole run.
Copy `server/env.example` to `server/.env`, write your key after `OPENAI_API_KEY=` (without the `#` in front),
and start with `npm run dev -- live`.

## Build another world

A world is one folder of text files. You need no code. Do the setup above first, then:

**1. Start one.** Its name is lower-case letters, digits and underscores, with a letter first.

```
npm run world -- new your_world
npm run dev -- rehearsal your_world
```

The first line writes `worlds/your_world/`, a small world that plays at once: every text in it says what
belongs in its place. The second starts the game with it.

**2. Replace the texts** in any editor while the game runs. About ten seconds after you save, it starts again with
your change. If something in it is wrong, you read which file and line, and the game goes on as it was. A new
world has about 620 texts, so start with `world.md`, then `crew.yaml`, then one challenge.

| File | What is in it |
|---|---|
| `world.md`, `guidance.md` | how the world works; how the AI judges and tells in it |
| `challenges/` | one file for each encounter, at least 8 (below) |
| `crew.yaml` | at least 5 people, each with two gifts, what each gift costs them, and an item they bring |
| `resting_places.yaml` | at least 2, each with 4 to 6 things to do there; each needs one that finds out what lies ahead, and one place must tend wounds |
| `items.yaml`, `rites.yaml`, `customs.yaml` | what the crew carry, do beforehand and hold to; at least 2 rites and 2 customs, more if they are to learn some on the road |
| `wounds.yaml`, `conditions.yaml`, `moods.yaml`, `stances.yaml` | what can befall them, the weather and hour, the scenery, and how someone steps forward |
| `setting.yaml`, `book.yaml` | a few words the AI is given, among them what this world calls its rites and customs (the heist has warm-ups and house rules); the game's title, own sentences and look. Both are ready to use |
| `example.yaml` | one encounter told well, which shows the AI the form. Optional, but live stories are better with it, and not written by `new`: see `worlds/salt_caravan/` |

A challenge is most of the work. Beside its opening, its signs and what is at stake it has:

- **three parts with 3 variants each:** what it asks for, what nobody may do there, and one more of your
  choice. Each game draws one variant of each, so the same challenge is a different one next time;
- **2 wounds** that only it leaves, each with the scar it becomes;
- **a note for each condition** in `conditions.yaml`: what that weather or hour changes here.

**3. See what is left.**

```
npm run world -- check your_world
```

It names what is wrong, every text still to write, and every picture and sound that isn't there yet, with its
file name and size.

The page reads your texts from `worlds/your_world/generated/client.json`, never from your files. `npm run dev`
writes it for you, and `npm run world -- build your_world` does if you changed something while the game was
off. It belongs with your texts: commit it too.

**4. Add pictures and sounds**, if you like. The game plays without: it draws a neutral cut-paper picture for
each one missing, and a missing sound is silent. Say in `book.yaml` how they are to look and sound
(`picture_style`, `sound_style`), then:

```
npm run world -- prompts your_world
```

This writes `worlds/your_world/prompts.md`: for each missing one whose text you have written, a prompt to paste
into any tool that makes pictures or sounds. Save each file under the name above its prompt, and it shows at
once. Pictures are WebP or PNG with a transparent background, but for `share.jpg`, the picture of a shared link,
which fills its whole area. Sounds are mp3; about a minute is a good length for music, which plays in a loop, since a longer
one takes much of a phone's memory.

**5. Set the look** in `book.yaml`: the title, the game's own sentences, such as the ending, and one of the two
looks. `look: paper` is an old storybook of torn paper, with a small stage, as in Salt Caravan, and what you get
without the line. `look: poster` is a film poster at night, with dark pages, beams of light, tall capitals and flat
shadows, as in `worlds/long_weekend/`. Each brings its own type and colours, and `colours` changes any of the ten. The
layout is the same in every world.

**6. Play it with live stories:** `npm run dev -- live your_world`. This is the real test of your
`guidance.md`, and it costs about as much as Salt Caravan does (above).

**Two worlds to learn from:** `worlds/salt_caravan/`, "Salt Caravan", with everything a world can have; and
`worlds/long_weekend/`, "The Long Weekend", a bank heist with pictures, sounds and a look of its own. Play the
second with `npm run dev -- rehearsal long_weekend`.

### Put your world online

Nobody has done this yet, so expect to look things up. The repository is prepared for
[Render](https://render.com), where `render.yaml` describes two services: the server and the site. In a copy
(fork) of your own:

1. **Your world:** commit `worlds/your_world/`, `generated/client.json` included, and push it to your copy.
2. **A key and a database:** create the two services from `render.yaml`. Render asks for `OPENAI_API_KEY` and for
   `DATABASE_URL`, the address of a Postgres database, where runs are kept. It also asks for `NTFY_TOPIC`,
   `NTFY_TOKEN` and `LANGSMITH_API_KEY`, which the game doesn't need. Set a monthly limit in OpenAI's dashboard:
   the game limits what one run may cost, not how many people play.
3. **Your world alone:** set `SETTING` to `your_world` in Render's dashboard, on **both** services. Visitors
   then get your game and a link to its source code, nothing else. Without `SETTING` you publish the owner's
   own site, with his legal notice.
4. **Your server's address:** once Render shows it, put it behind `/api/*` in `render.yaml` in place of the
   owner's, and push.
5. **Deploy both services** with *Manual Deploy* in the dashboard. Later pushes to `main` go live by
   themselves once the checks in `.github/workflows/checks.yml` pass, which GitHub runs for each push. In a
   fork, switch them on first, on its *Actions* tab: without checks, Render deploys nothing by itself.
6. **Shared links:** a shared link shows a picture once `book.yaml` has the site's address as `host`, without
   `https://`, and `pictures/share.jpg` is there. Then run `npm run world -- build your_world` and push.
7. **Legal pages:** your game comes without any. If your country asks for a legal notice or a privacy page,
   write your own. The game keeps a random run id, the reading pace and the sound settings in the player's
   browser; the server keeps the run and sends its content and the player's choices to OpenAI.
8. **Your source:** if you changed the code, the licence asks you to offer it. Give its address as
   `source_url` in `book.yaml`.

More about hosting: `.context/deployment.md`, which describes the owner's own site.

## More

`.context/development.md` (commands), `concept/decisions.md` (the game's design decisions),
`.context/decisions.md` (technical decisions).

## Made with AI

A language model writes the stories while you play. The worlds, the pictures and much of the code
were also made with AI.

## Owner and licence

Maintained by Odin Mühlenbein ([@OdinMB](https://github.com/OdinMB)).

[AGPL-3.0](LICENSE): you may use, change and share this, and if you host a changed version for
others, you must offer them its source. Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).
