# Salt Caravan

An experiment in game design: the designer writes people, places and stakes in plain sentences,
and an AI judges what happens and tells it as a story. No rule table says what helps against what.

Salt Caravan is the demo, a browser roguelike. You lead a salt caravan's crew across a desert,
choose who steps forward at each threshold, how they behave and what they carry, and a language
model decides the outcome from the whole situation. The game itself enforces the limits on harm.

**Status:** a solo hobby project in development.

## Build another world

The game's people, places, items and consequences are YAML files in one folder,
`server/src/narrative_rogue/content/data/salt_caravan/`. The code around them loads a setting,
rolls a run, has a model judge and tell each encounter, and keeps the outcome within bounds. A
second setting has not been tried yet: expect to adapt the judge's prompt
(`server/src/narrative_rogue/arbiter/prompt.py`), which holds the world's laws and some desert
wording, and the client's look and art.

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
