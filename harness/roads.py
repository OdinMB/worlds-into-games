"""The road loop: bots play whole roads through the game's own HTTP API, in-process (no port),
on a run store under the output folder, and the run reports how the roads went. The promises it
checks are in `promises.py`, what it writes in `report.py`.

What it can show: whether the game loop carries a crew from the first threshold to the end,
where runs end and how, what the crew gain and lose along the road, what the bots did at each
resting place (actions by kind, items paid and gained) and what the game refused, the exchanges,
refused Set outs, untold and retold thresholds, and broken promises of the telling stream (a
step with no beat, a told threshold that does not move the run on) and of the resting places (a
recon that revealed nothing new, a visit with more than three actions taken). What it can't:
the rehearsal judge's outcomes are drawn at random within each encounter's legal picks, so its
statistics say nothing about balance or about whether outcomes follow from the loadout; under
the Haiku judge they say a little, and nothing about the real arbiter.
"""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any

import httpx
from langchain_core.language_models import BaseChatModel

import bot
from promises import action_problems, offered, telling_problems
from report import build as build_report
from report import episode_text, write_report

View = dict[str, Any]
ModelFor = Callable[[Any, str], BaseChatModel]

# Set outs one threshold may take: the bot's own, its fallback after a refusal, and Set outs
# again after an untold telling (the game's three attempts each).
MAX_SET_OUTS = 4
# What the tally counts of the requests before Set out.
_COUNTED = ("trade", "recon", "tend", "learn", "exchange", "items_paid", "items_gained")


def _events(body: str) -> list[tuple[str, View]]:
    """A server-sent event stream as (name, payload) pairs."""
    events = []
    for block in body.split("\n\n"):
        name, data = None, None
        for line in block.splitlines():
            if line.startswith("event: "):
                name = line[len("event: "):]
            elif line.startswith("data: "):
                data = json.loads(line[len("data: "):])
        if name is not None:
            events.append((name, data or {}))
    return events


def _tally(tally: Counter[str], request: tuple[str, View], before: View) -> None:
    """Count one request the game took: an exchange, or an action by its kind with the item
    paid for it and the items a trade gained."""
    route, body = request
    if route == "exchange":
        tally["exchange"] += 1
        return
    action = offered(before, body["action"])
    effect = action["effect"] if action else {"kind": "unknown"}
    tally[effect["kind"]] += 1
    tally["items_paid"] += body.get("paid") is not None
    tally["items_gained"] += len(effect.get("gains", ()))


async def _play_before(client: httpx.AsyncClient, run: View, requests: list[tuple[str, View]],
                       seed: int, tally: dict[str, Any]) -> View:
    """Post the requests before Set out in order and tally them; the run view after the last
    taken."""
    for route, body in requests:
        answer = await client.post(f"/api/runs/{run['id']}/{route}", json=body)
        if answer.status_code == 422:
            for problem in answer.json()["problems"]:
                tally["actions_refused"][problem] += 1
            continue
        if answer.status_code != 200:
            tally["violations"].append(
                f"seed {seed}: {route} answered {answer.status_code} at {run['position']}")
            continue
        after = answer.json()
        _tally(tally["actions"], (route, body), run)
        tally["violations"] += [f"seed {seed}, before threshold {run['position']}: {p}"
                                for p in action_problems((route, body), run, after)]
        run = after
    return run


async def _play_one(client: httpx.AsyncClient, catalogue: View, seed: int, style: str,
                    crew: str, tally: dict[str, Any], keep_episode: bool) -> tuple[View, str]:
    rng = random.Random(f"simulate:{seed}")
    player = bot.player_for_run(style, rng)
    body = {"randomize": True} if crew == "randomize" else {
        "crew": bot.starting_crew(catalogue, rng)}
    response = await client.post("/api/runs", json=body)
    if response.status_code != 201:
        tally["violations"].append(f"seed {seed}: starting a run answered {response.status_code}")
        return {"seed": seed, "player": player, "end": "stuck", "crossed": 0, "lost": []}, ""
    run = response.json()
    episode = [f"# Run with seed {seed}, played {player}", ""]
    untold = 0
    while run["end"] is None:
        # The resting place and exchanges before the threshold, played once: after an untold
        # telling what was taken stands, and the visit is closed.
        run = await _play_before(client, run, bot.prepare(player, run, rng), seed, tally)
        threshold = run["next"]
        told = False
        for attempt in range(MAX_SET_OUTS):
            choice = (bot.set_out(player, run, catalogue, rng) if attempt == 0 or told is None
                      else bot.fallback(run, catalogue))
            answer = await client.post(f"/api/runs/{run['id']}/set-out",
                                       params={"position": run["position"]}, json=choice)
            if answer.status_code == 422:
                for problem in answer.json()["problems"]:
                    tally["refused"][problem] += 1
                told = False
                continue
            if answer.status_code != 202:
                tally["violations"].append(
                    f"seed {seed}: Set out answered {answer.status_code} at {run['position']}")
                break
            telling = await client.get(f"/api/runs/{run['id']}/telling")
            events = _events(telling.text)
            tally["tellings"] += 1
            tally["retold"] += sum(1 for name, _ in events if name == "retold")
            tally["violations"] += [f"seed {seed}, threshold {run['position']}: {p}"
                                    for p in telling_problems(events, run)]
            if keep_episode:
                episode.append(episode_text(run["position"], threshold, events))
            if not events or events[-1][0] not in ("told", "untold"):
                break
            name, payload = events[-1]
            if name == "untold":
                untold += 1
                tally["untold"] += 1
                run = payload["run"]
                told = None  # Set out again with the bot's own choice
                continue
            run = payload["run"]
            told = True
            break
        if told is not True:
            break
    end = run["end"]["reason"] if run["end"] else "stuck"
    if end == "stuck":
        tally["violations"].append(f"seed {seed}: the run could not go on at {run['position']}")
    lost = [m["member"] for m in run["crew"] if m["status"] == "lost"]
    detail = {"seed": seed, "player": player, "end": end, "crossed": len(run["history"]),
              "lost": lost, "untold": untold, "id": run["id"]}
    tally["histories"].append(run["history"])
    return detail, "\n".join(episode) if keep_episode else ""


async def play(out: Path, *, runs: int, seed: int, style: str, crew: str,
               model_for: ModelFor, episodes: int, judge: str,
               world: str = "salt_caravan") -> View:
    """Play `runs` roads of `world` one after another and return the report."""
    from worlds_into_games.api.app import AppParts, create_app
    from worlds_into_games.api.tellings import Tellings
    from worlds_into_games.content.loader import load_content, setting_dir
    from worlds_into_games.run.file_store import FileRunStore
    from worlds_into_games.settings import DEFAULT_WORLDS_DIR, load_settings

    content = load_content(setting_dir(DEFAULT_WORLDS_DIR, world))
    worlds = {content.setting.name: content}
    store = FileRunStore(out / "runs")
    tellings = Tellings(store, worlds, model_for, retry_pauses=())
    seeds = iter(range(seed, seed + runs))
    current = {"seed": seed}
    # The cap a deployed game starts with (no RUN_SPEND_CAP_USD); the offline judges spend
    # nothing against it. The logging is the caller's.
    app = create_app(
        load_settings({"ARBITER": judge}),
        parts=AppParts(worlds, store, tellings, seed=lambda: current["seed"]),
        configure_logging=False,
    )
    tally: dict[str, Any] = {"violations": [], "refused": Counter(), "tellings": 0,
                             "untold": 0, "retold": 0, "histories": [],
                             "actions": Counter(dict.fromkeys(_COUNTED, 0)),
                             "actions_refused": Counter()}
    details: list[View] = []
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://simulate") as client:
            catalogue = (await client.get("/api/content")).json()
            for index, run_seed in enumerate(seeds):
                current["seed"] = run_seed
                detail, text = await _play_one(client, catalogue, run_seed, style, crew, tally,
                                               keep_episode=index < episodes)
                details.append(detail)
                if text:
                    (out / "episodes").mkdir(parents=True, exist_ok=True)
                    (out / "episodes" / f"run-{index + 1:03d}-seed-{run_seed}.md").write_text(
                        text, encoding="utf-8")
    finally:
        await tellings.close()

    spend = {"calls": 0, "dollars": 0.0, "unreported": 0}
    for detail in details:
        if detail.get("id"):
            state_spend = store.load(detail["id"]).spend
            spend["calls"] += state_spend.calls
            spend["dollars"] += state_spend.dollars
            spend["unreported"] += state_spend.unreported
    if spend["dollars"] > 0:
        tally["violations"].append(f"the offline judge spent ${spend['dollars']:.4f}")
    return build_report(details, tally, spend, world=world, runs=runs, judge=judge, style=style,
                        road_length=len(store.load(details[0]["id"]).road)
                        if details[0].get("id") else 0)


def model_factory(judge: str, relay_port: int | None) -> ModelFor:
    from worlds_into_games.api.rehearsal import rehearsal

    if judge == "rehearsal":
        return partial(rehearsal, pause_s=0)
    if judge == "haiku":
        import sys

        from worlds_into_games.engine.claude_cli import ClaudeCliChatModel

        if relay_port is None:
            raise ValueError("the Haiku judge needs the launcher's relay")
        command = (sys.executable, "-B", str(Path(__file__).with_name("relay_client.py")),
                   str(relay_port))
        return lambda encounter, seed: ClaudeCliChatModel(command=command)
    raise ValueError(f"unknown judge {judge!r}")


def main(args: argparse.Namespace) -> int:
    import asyncio

    from worlds_into_games.logging import setup_logging

    setup_logging("WARNING")
    out = args.out.resolve()
    report = asyncio.run(play(
        out, runs=args.runs, seed=args.seed, style=args.player, crew=args.crew,
        model_for=model_factory(args.judge, args.relay_port), episodes=args.episodes,
        judge=args.judge, world=args.world,
    ))
    summary = write_report(out, report)
    print(summary.read_text(encoding="utf-8"))
    return 1 if report["violations"] else 0
