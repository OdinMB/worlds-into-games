// What a command line of `npm run dev` asks for.

/** Who can tell the stories, as `ARBITER` names them (server/src/worlds_into_games/settings.py). */
const MODES = ["live", "haiku", "rehearsal"];

/**
 * The `mode` and the `world` that `args` name, in either order, each undefined where none is named. Without
 * a world there, `SETTING` in `env` names it. `worlds` are those there are. Throws, with a sentence for
 * whoever typed it, for anything else.
 */
export function readArgs(args, env, worlds) {
  const modes = args.filter((word) => MODES.includes(word));
  const named = args.filter((word) => worlds.includes(word));
  const unknown = args.find((word) => !MODES.includes(word) && !worlds.includes(word));
  if (unknown !== undefined) throw new Error(`There is no world called "${unknown}".\n\n${usage(worlds)}`);
  for (const several of [modes, named]) {
    if (several.length > 1) throw new Error(`Name one of these, not both: ${several.join(", ")}.\n\n${usage(worlds)}`);
  }
  const world = named[0] ?? (env.SETTING || undefined);
  if (world !== undefined && !worlds.includes(world)) {
    throw new Error(`SETTING in your terminal names a world that isn't there: "${world}".\n\n${usage(worlds)}`);
  }
  return { mode: modes[0], world };
}

function usage(worlds) {
  return [
    "npm run dev -- rehearsal <world>   placeholder stories, free",
    "npm run dev -- haiku <world>       stories by Claude Haiku, through Claude Code on this computer",
    "npm run dev -- live <world>        the real stories, which need an OpenAI key and cost money",
    "",
    `Worlds: ${worlds.join(", ")}`,
    "To start a new one: npm run world -- new <name>",
  ].join("\n");
}
