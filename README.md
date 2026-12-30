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
  well, which shows the AI the form (optional). `book.yaml`: the game's own sentences, the ending's among
  them, each with a neutral one where you leave it out; the title and the lines a shared link shows; the
  book's `colours` (`umber`, `mid`, `far`, `sand`, `ochre`, `terracotta`, `kraft`, `soot`, `sage` and
  `pale`, for example `sand: "#efddbc"`); `host`, the address you publish it at, without `https://`, since
  a shared link shows no picture without one; and the exact length of a loop prepared for one (leave
  `loops` out for any other). The file is optional.
- `pictures/` (optional): `crew/halima.webp` is Halima, by the id in `crew.yaml`, and so on for `items`,
  `gifts`, `rites`, `customs`, `challenges` and `places`. `book/` holds the book's own:
  `camp`, `company`, `arch`, `token`, `set-out`, `here-mark`, `rest-mark` and `end-mark`. WebP, PNG or
  SVG. The game draws a neutral cut-paper picture for each one that isn't there. Beside the folders lie
  the tab's icon, `icon.png` (512 by 512) and, if you like, `icon.ico` and `icon-touch.png` (180 by 180),
  and `share.jpg` (1200 by 630), the picture of a shared link.
- `sounds/` (optional), all mp3: `music/road`, `music/reading` and `music/background`, which play in a
  loop, `set-out`, and one for each member in `crew/` and each challenge in `encounters/`, by id. About
  a minute is a good length for a loop, since a longer one takes much of a phone's memory. What isn't
  there is silent.
- `generated/client.json`: what the client reads of the texts. The commands below write it.

Once the setup under "Run it" is done, start one of your own, from the repository root:

```
npm run world -- new your_world
npm run dev -- rehearsal your_world
```

The first line writes a small world that plays at once: every text in it says what belongs in its place.
The second starts the game with placeholder stories. Leave it running and replace the texts one by one in
any editor: a few seconds after you save, the game starts again with your change. If something in it is
wrong, you read which file and line, and the game goes on as it was. A picture or a sound shows up as soon
as you save it under its name.

```
npm run world -- check your_world      # what is wrong, and what is still to do
npm run world -- prompts your_world    # a prompt for each picture and sound that isn't there yet
```

A run needs at least 8 challenges, 5 crew, 2 resting places (one that treats wounds), 2 rites, 2
customs and a stance. Most of the writing is in the challenges: each has several parts with three
variants apiece. With more rites and customs than the minimum, the crew have something left to learn
on the road.

To publish your world, set the variable `SETTING=your_world` both where the server runs and where the
client is built (`npm run client:build`), and have your site pass `/api/*` on to your own server (in
`render.yaml` that address is the owner's). You then get your game alone, with a link to its source code:
`source_url` in `book.yaml`, or this repository. Without `SETTING` you would publish the owner's own site,
legal notice included.

No code changes. The cut-paper style, the type and the layout are the same in every world. A small second world, a heist, has been played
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
`server/env.example` and run `npm run dev`. The name of a world after either plays that one:
`npm run dev -- live your_world`.

More: `.context/development.md` (commands), `concept/decisions.md` (the game's design decisions),
`.context/decisions.md` (technical decisions).

## Made with AI

A language model writes the stories while you play. The world, the pictures and much of the code
were also made with AI.

## Owner and licence

Maintained by Odin Mühlenbein ([@OdinMB](https://github.com/OdinMB)).

[AGPL-3.0](LICENSE): you may use, change and share this, and if you host a changed version for
others, you must offer them its source. Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).
