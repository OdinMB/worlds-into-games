"""Simulated runthroughs: bots play whole roads of the game with the offline judge, and the run
reports how the roads went. One foreground command, hermetic under `guard.py`.

    server/venv/bin/python -B harness/simulate.py --out <empty folder outside the repo> [options]

It serves nothing and opens no port: the bot calls the game's own HTTP API in-process. It writes
only under `--out`: the runs' files, `report.json`, `summary.md` and the episodes it was asked to
keep. Every option is in `--help` and in README.md.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import subprocess
import sys
from pathlib import Path

import guard
import relay

HARNESS = Path(__file__).resolve().parent
REPO = HARNESS.parent
ENV_EXAMPLE = REPO / "server" / "env.example"

# Where the product's model clients read an outward base URL; the offline judge reads none.
TARGET_NAMES = (
    "OPENAI_BASE_URL",
    "OPENAI_API_BASE",
    "LANGSMITH_ENDPOINT",
    "LANGCHAIN_ENDPOINT",
)

# The offline judges the simulator may run (no key, no spend, nothing leaves the machine).
# rehearsal: the game's keyless canned judge, sealed and instant. haiku: Claude Haiku through
# the Claude Code CLI, about a minute an encounter, its calls relayed by the launcher.
JUDGES = ("rehearsal", "haiku")
PLAYERS = ("random", "bold", "cautious", "mixed")
WORLDS = sorted(path.name for path in (REPO / "worlds").iterdir() if path.is_dir())


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="simulate.py",
        description="Bots play whole roads with the offline judge; the run reports how they went.",
    )
    parser.add_argument("--out", type=Path, required=True,
                        help="a new or empty folder outside the repository; all output goes here")
    parser.add_argument("--world", choices=WORLDS, default="salt_caravan",
                        help="the world whose roads are played (default salt_caravan)")
    parser.add_argument("--runs", type=int, default=20,help="how many roads to play (default 20)")
    parser.add_argument("--seed", type=int, default=1,
                        help="the first run's seed; run i uses seed + i (default 1)")
    parser.add_argument("--player", choices=PLAYERS, default="mixed",
                        help="how the bot fills a loadout (default mixed: each run draws one)")
    parser.add_argument("--crew", choices=("pick", "randomize"), default="pick",
                        help="start each run with the bot's own five, or the game's randomize")
    parser.add_argument("--judge", choices=JUDGES, default="rehearsal",
                        help="the offline judge behind the game (default rehearsal)")
    parser.add_argument("--episodes", type=int, default=1,
                        help="how many runs' episodes to keep as a reader reads them (default 1)")
    parser.add_argument("--timeout", type=float, default=600.0,
                        help="seconds before the whole run is stopped (default 600)")
    parser.add_argument("--guard-test", choices=guard.GUARD_TEST_CASES,
                        help="plant one breach after the environment is cleared; the run must "
                             "exit non-zero")
    parser.add_argument("--guard-only", action="store_true",
                        help="check the guard (and start the judge's relay), then stop before "
                             "anything plays")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--relay-port", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    if args.episodes < 0:
        parser.error("--episodes must not be negative")
    return args


def fixtures(args: argparse.Namespace) -> dict[str, str]:
    """The only product settings the child sees."""
    return {"ENVIRONMENT": "development", "LOG_LEVEL": "WARNING", "ARBITER": args.judge}


def launch(args: argparse.Namespace, argv: list[str]) -> int:
    """The parent: checks the output folder, then starts the child with an environment built from
    nothing and stops it at the timeout."""
    problems = guard.check_out_folder(args.out, REPO)
    if problems:
        print(guard.GuardRefused(problems), file=sys.stderr)
        return 2
    out = args.out.resolve()
    env = guard.child_environment(out, fixtures(args), parent=os.environ)
    for folder in (out / "home", out / "tmp"):
        folder.mkdir(parents=True, exist_ok=True)
    # The child runs in the output folder, so it is handed the folder's absolute path (argparse
    # keeps the last --out).
    command = [sys.executable, "-B", str(Path(__file__).resolve()), *argv, "--out", str(out),
               "--child"]
    with contextlib.ExitStack() as stack:
        if args.judge == "haiku":
            # The Haiku judge's calls leave the seal only through the launcher (relay.py).
            judge = stack.enter_context(relay.Relay(out, session=os.environ))
            command += ["--relay-port", str(judge.port)]
            print(f"simulate: Haiku judge relay on 127.0.0.1 port {judge.port}", flush=True)
        try:
            return subprocess.run(command, env=env, cwd=out, timeout=args.timeout).returncode
        except subprocess.TimeoutExpired:
            print(f"simulate: stopped at the {args.timeout:.0f} s timeout", file=sys.stderr)
            return 124


def check_child(args: argparse.Namespace) -> guard.NetworkBlock:
    """The child, before anything plays: plant the guard test if asked, load the product's
    configuration, assert the environment and targets, and block the network."""
    if args.guard_test:
        guard.plant(args.guard_test, os.environ)

    from worlds_into_games.settings import load_settings

    settings = load_settings(os.environ)
    problems = guard.environment_problems(
        os.environ, fixtures(args), guard.env_example_names(ENV_EXAMPLE)
    )
    problems += guard.target_problems({name: os.environ.get(name) for name in TARGET_NAMES})
    if settings.openai_api_key:
        problems.append("an OpenAI key is set")
    out = args.out.resolve()
    if Path.cwd().resolve() != out:
        problems.append("the child does not run in the output folder")
    if problems:
        raise guard.GuardRefused(problems)

    block = guard.NetworkBlock()
    block.install()
    if args.guard_test == "network":
        import httpx

        try:
            httpx.get("https://example.com/", timeout=5)
        except Exception:
            raise guard.GuardRefused(["the planted request off the machine"]) from None
        print("hermetic-guard: FAILED: a request left the machine", file=sys.stderr)
        raise SystemExit(3)
    return block


def child(args: argparse.Namespace) -> int:
    # Play this checkout's game: in a worktree the installed package is the main folder's.
    sys.path.insert(0, str(REPO / "server" / "src"))
    try:
        block = check_child(args)
    except guard.GuardRefused as refused:
        print(refused, file=sys.stderr)
        return 2
    if args.judge == "haiku" and args.relay_port is None:
        print(guard.GuardRefused(["the Haiku judge has no relay"]), file=sys.stderr)
        return 2
    print(guard.GUARD_LINE, flush=True)
    if args.guard_only:
        return 0

    import roads

    code = roads.main(args)
    if block.refused:
        print("hermetic-guard: the run tried to reach " + "; ".join(block.refused),
              file=sys.stderr)
        return 3
    return code


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    args = parse_args(argv)
    if args.child:
        return child(args)
    return launch(args, [a for a in argv if a != "--child"])


if __name__ == "__main__":
    raise SystemExit(main())
