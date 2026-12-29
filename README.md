# Salt Caravan

For worldbuilders and storytellers: you write people, places and stakes in plain sentences, and an
AI judges what happens and tells it as a story, in place of the stats, rules and code that usually
settle a game's outcomes. The idea isn't new; this is one exploration of it.

Salt Caravan is the demo, a browser roguelike. You lead a salt caravan's crew across a desert,
choose who steps forward at each threshold, how they behave and what they carry, and a language
model decides the outcome from the whole situation. The game itself enforces the limits on harm.

**Status:** a solo hobby project in development.

## Build another world

A world is one folder of text files. Salt Caravan's is
`server/src/worlds_into_games/content/data/salt_caravan/`:

- `world.md`: how the world works. `guidance.md`: how the AI judges and tells in it.
- `challenges/`, `crew.yaml`, `items.yaml`, `rites.yaml`, `customs.yaml`, `stances.yaml`,
  `conditions.yaml`, `moods.yaml`, `wounds.yaml`, `resting_places.yaml`: what is in it.
- `setting.yaml`: a few words the game uses in its own sentences. `example.yaml`: one encounter told
  well, which shows the AI the form (optional).

Copy the folder, rewrite it, and start the server with `SETTING=<your folder>`. It lists what is
missing. A run needs 8 challenges, 5 crew, 2 resting places (one that treats wounds), 2 rites, 2
customs and a stance. Then run `scripts/write_catalogue.py` with the same `SETTING`, so the client
knows your crew.

No Python changes. The pictures and the book's look are Salt Caravan's, and so are a few words in
the client. A complete second world has not been tried yet.

## Run it

You need Python, Node and, for live stories, an OpenAI API key (stories cost money). From the
repository root:

```
python -m venv server/venv
server/venv/bin/pip install -r server/requirements-dev.txt
server/venv/bin/pip install --no-deps -e server
npm run client:install
npm run dev -- rehearsal
```

Then open <http://localhost:5173/play/>; the pages before the game are at <http://localhost:5173/>.

On Windows, use `server/venv/Scripts/` in place of `server/venv/bin/`. `rehearsal` needs no key and
fills encounters with placeholder text. For live stories, set the variables listed in
`server/env.example` and run `npm run dev`.

More: `.context/development.md` (commands), `concept/decisions.md` (the game's design decisions),
`.context/decisions.md` (technical decisions).

## Made with AI

A language model writes the stories while you play. The world, the pictures and much of the code
were also made with AI.

## Owner and licence

Maintained by Odin Mühlenbein ([@OdinMB](https://github.com/OdinMB)).

[AGPL-3.0](LICENSE): you may use, change and share this, and if you host a changed version for
others, you must offer them its source. Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).
