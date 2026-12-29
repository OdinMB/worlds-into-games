# Salt Caravan

For worldbuilders and storytellers: you write people, places and stakes in plain sentences, and an
AI judges what happens and tells it as a story, in place of the stats, rules and code that usually
settle a game's outcomes. The idea isn't new; this is one exploration of it.

Salt Caravan is the demo, a browser roguelike. You lead a salt caravan's crew across a desert,
choose who steps forward at each threshold, how they behave and what they carry, and a language
model decides the outcome from the whole situation. The game itself enforces the limits on harm.

**Status:** a solo hobby project in development.

## Build another world

A world is one folder. Salt Caravan's is `worlds/salt_caravan/`:

- `world.md`: how the world works. `guidance.md`: how the AI judges and tells in it.
- `challenges/`, `crew.yaml`, `items.yaml`, `rites.yaml`, `customs.yaml`, `stances.yaml`,
  `conditions.yaml`, `moods.yaml`, `wounds.yaml`, `resting_places.yaml`: what is in it.
- `setting.yaml`: a few words the game uses in its own sentences. `example.yaml`: one encounter told
  well, which shows the AI the form (optional). `book.yaml`: the book's title and own sentences
  (optional; not shown yet, the client still has Salt Caravan's), and the exact length of a loop
  prepared for one (leave `loops` out for any other).
- `pictures/` (optional): `crew/halima.webp` is Halima, by the id in `crew.yaml`, and so on for `items`,
  `gifts`, `rites`, `customs`, `challenges` and `places`. `book/` holds the book's own:
  `camp`, `company`, `arch`, `token`, `set-out`, `here-mark`, `rest-mark` and `end-mark`. WebP, PNG or
  SVG. The game draws a neutral cut-paper picture for each one that isn't there.
- `sounds/` (optional), all mp3: `music/road`, `music/reading` and `music/background`, which play in a
  loop, `set-out`, and one for each member in `crew/` and each challenge in `encounters/`, by id. About
  a minute is a good length for a loop, since a longer one takes much of a phone's memory. What isn't
  there is silent.
- `generated/client.json`: what the client reads of the texts. The command below writes it.

Copy the folder under a name of lower-case letters, digits and underscores, delete its `pictures/` and
`sounds/`, and rewrite its files one by one. Rewrite or delete `example.yaml` too, or the AI is shown a
scene from the desert, and `book.yaml`, or your book keeps Salt Caravan's title and your music is cut to
the length of its loops. Then, once the setup under "Run it" is done, from the repository root:

```
export SETTING=your_world      # PowerShell: $env:SETTING="your_world"
server/venv/bin/python -m worlds_into_games.world_kit build your_world
npm run dev -- rehearsal
```

The second line says which file and field still needs what, and writes nothing until nothing is
missing; the server doesn't start before that either. Neither notices changes to these files: after
each one, run the second line again and restart the game.

A run needs at least 8 challenges, 5 crew, 2 resting places (one that treats wounds), 2 rites, 2
customs and a stance. Most of the writing is in the challenges: each has several parts with three
variants apiece. With more rites and customs than the minimum, the crew have something left to learn
on the road.

No Python changes. The book's look is Salt Caravan's, and so are some of the client's own sentences,
among them the ending's. A small second world, a heist, has been played
through with placeholder stories; none has been played with live ones yet.

## Run it

You need Python, Node and, for live stories, an OpenAI API key (stories cost money). From the
repository root:

```
python -m venv server/venv
server/venv/bin/python -m pip install -r server/requirements-dev.txt
server/venv/bin/python -m pip install --no-deps -e server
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
