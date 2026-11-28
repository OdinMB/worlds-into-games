"""The road loop: bots play whole roads through the game's own HTTP API, in-process (no port),
on a run store under the output folder, and the run reports how the roads went.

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

View = dict[str, Any]
ModelFor = Callable[[Any, str], BaseChatModel]

# Set outs one threshold may take: the bot's own, its fallback after a refusal, and Set outs
# again after an untold telling (the game's three attempts each).
MAX_SET_OUTS = 4
# Actions one visit to a resting place allows, the game's rule as the player reads it.
ACTIONS_PER_REST = 3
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


def _telling_problems(events: list[tuple[str, View]], before: View) -> list[str]:
    """What a player would see as broken in one telling's events."""
    problems = []
    names = [name for name, _ in events]
    if not names or names[-1] not in ("told", "untold"):
        return ["the telling did not end with told or untold"]
    if names.count("told") + names.count("untold") != 1:
        problems.append("the telling ended more than once")
    if names[-1] != "told":
        return problems
    # Only the attempt after the last retold is the story the player keeps.
    last = len(names) - 1 - names[::-1].index("retold") if "retold" in names else -1
    kept = events[last + 1 : -1]
    steps = [p["turn"] for n, p in kept if n == "step"]
    ends = [p["turn"] for n, p in kept if n == "step-end"]
    if len(steps) != 3:
        problems.append(f"the told story has {len(steps)} steps, not 3")
    if steps != ends:
        problems.append("a step opened without its step-end, or out of order")
    for turn in steps:
        if not any(n == "beat" and p["turn"] == turn for n, p in kept):
            problems.append(f"step {turn} has no beat")
    after = events[-1][1]["run"]
    if after["position"] != before["position"] + 1:
        problems.append("a told threshold did not move the run on by one")
    if after["phase"] not in ("road", "ended"):
        problems.append(f"after told the run is in phase {after['phase']!r}")
    if (after["end"] is None) == (after["phase"] == "ended"):
        problems.append("the run's end and its phase disagree")
    return problems


def _offered(run: View, action_id: str) -> View | None:
    """The action `action_id` of the resting place the run stands at, as the view shows it."""
    rest = run.get("rest")
    return next((a for a in rest["actions"] if a["id"] == action_id), None) if rest else None


def _found(run: View) -> int:
    """How many parts face-up and clues heard the view shows of the road ahead."""
    known = ([run["next"]] if run.get("next") else []) + list(run.get("ahead", []))
    return sum(len(threshold["face_up"]) + len(threshold["clues"]) for threshold in known)


def _action_problems(request: tuple[str, View], before: View, after: View) -> list[str]:
    """What a player would see as broken after one request before Set out the game took."""
    route, body = request
    if route != "rest/action":
        return []
    problems = []
    action = _offered(before, body["action"])
    if action is not None and action["effect"]["kind"] == "recon" and \
            _found(after) <= _found(before):
        problems.append(f"the recon {body['action']!r} revealed nothing new")
    taken = sum(a["taken"] for a in after["rest"]["actions"]) if after.get("rest") else 0
    if taken > ACTIONS_PER_REST:
        problems.append(f"a visit has {taken} actions taken; {ACTIONS_PER_REST} at most")
    return problems


def _tally(tally: Counter[str], request: tuple[str, View], before: View) -> None:
    """Count one request the game took: an exchange, or an action by its kind with the spare
    paid for it and the items a trade gained."""
    route, body = request
    if route == "exchange":
        tally["exchange"] += 1
        return
    action = _offered(before, body["action"])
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
                                for p in _action_problems((route, body), run, after)]
        run = after
    return run


def _episode_text(index: int, threshold: View, events: list[tuple[str, View]]) -> str:
    """One told threshold as a reader reads it."""
    lines = [f"## {index + 1}. {threshold['challenge']['name']}", "",
             threshold["challenge"]["opening"], ""]
    for name, payload in events:
        if name == "retold":
            lines += ["*(The teller loses the thread, and begins again.)*", ""]
        elif name == "step":
            lines += [f"### {payload['title']}", ""]
        elif name == "beat":
            lines += [f"- **{payload['actor']}**: {payload['line']}"]
        elif name == "step-end":
            consequence = payload["consequence"]
            if consequence:
                word = "Gained" if consequence["kind"] == "gained" else "Lost"
                grave = " (grave)" if consequence["grave"] else ""
                target = f", {consequence['target']}" if consequence["target"] else ""
                lines += ["", f"> {word}{grave}: {consequence['name']}{target}", ""]
            else:
                lines += [""]
        elif name == "told":
            lines += [payload["epilogue"], ""]
            lines += [f"- {d['member']}: {d['line']}" for d in payload["debrief"]]
            lines += ["", "Deciding: " + "; ".join(payload["reveal"]["deciding"]), ""]
        elif name == "untold":
            lines += [f"*(Untold: {payload['failure']}.)*", ""]
    return "\n".join(lines)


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
            answer = await client.post(f"/api/runs/{run['id']}/set-out", json=choice)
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
                                    for p in _telling_problems(events, run)]
            if keep_episode:
                episode.append(_episode_text(run["position"], threshold, events))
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
               model_for: ModelFor, episodes: int, judge: str) -> View:
    """Play `runs` roads one after another (the game keeps one open run) and return the report."""
    from narrative_rogue.api.app import app
    from narrative_rogue.api.runs import (
        get_content,
        get_seed,
        get_spend_cap,
        get_store,
        get_tellings,
    )
    from narrative_rogue.api.tellings import Tellings
    from narrative_rogue.content.loader import DEFAULT_SETTING_DIR, load_content
    from narrative_rogue.run.store import RunStore
    from narrative_rogue.settings import DEFAULT_RUN_SPEND_CAP_USD

    content = load_content(DEFAULT_SETTING_DIR)
    store = RunStore(out / "runs", content_hash=content.content_hash())
    tellings = Tellings(store, content, model_for, retry_pauses=())
    seeds = iter(range(seed, seed + runs))
    current = {"seed": seed}

    app.dependency_overrides[get_content] = lambda: content
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_tellings] = lambda: tellings
    app.dependency_overrides[get_seed] = lambda: current["seed"]
    # The cap a deployed game starts with; the offline judges spend nothing against it.
    app.dependency_overrides[get_spend_cap] = lambda: DEFAULT_RUN_SPEND_CAP_USD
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
        app.dependency_overrides.clear()

    spend = {"calls": 0, "dollars": 0.0, "unreported": 0}
    for detail in details:
        if detail.get("id"):
            state_spend = store.load(detail["id"]).spend
            spend["calls"] += state_spend.calls
            spend["dollars"] += state_spend.dollars
            spend["unreported"] += state_spend.unreported
    if spend["dollars"] > 0:
        tally["violations"].append(f"the offline judge spent ${spend['dollars']:.4f}")
    return _report(details, tally, spend, runs=runs, judge=judge, style=style,
                   road_length=len(store.load(details[0]["id"]).road) if details[0].get("id")
                   else 0)


def _report(details: list[View], tally: dict[str, Any], spend: View, *, runs: int, judge: str,
            style: str, road_length: int) -> View:
    ended = Counter({"arrived": 0, "too-few-walk": 0, "left": 0, "stuck": 0})
    ended.update(detail["end"] for detail in details)
    reached = [sum(1 for d in details if d["crossed"] >= i) for i in range(road_length + 1)]
    per_threshold = []
    for index in range(road_length):
        records = [h[index] for h in tally["histories"] if len(h) > index]
        per_threshold.append({
            "index": index,
            "gained": sum(len(r["gained"]) for r in records),
            "lost": sum(len(r["lost"]) for r in records),
            "stayed_behind": sum(len(r["stayed_behind"]) for r in records),
        })
    return {
        "runs": runs, "judge": judge, "style": style, "road_length": road_length,
        "ended": dict(ended), "reached": reached,
        "crossed_mean": round(sum(d["crossed"] for d in details) / len(details), 2),
        "lost_mean": round(sum(len(d["lost"]) for d in details) / len(details), 2),
        "tellings": tally["tellings"], "untold": tally["untold"], "retold": tally["retold"],
        "refused": dict(tally["refused"]), "violations": tally["violations"],
        "spend": spend,
        "actions": {**tally["actions"], "refused": dict(tally["actions_refused"])},
        "per_threshold": per_threshold,
        "runs_detail": [{k: v for k, v in d.items() if k != "id"} for d in details],
    }


def write_report(out: Path, report: View) -> Path:
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    ended = report["ended"]
    lines = [
        f"# {report['runs']} simulated roads ({report['judge']} judge, {report['style']} play)",
        "",
        f"- Ended: {ended['arrived']} arrived, {ended['too-few-walk']} with too few to walk on, "
        f"{ended['left']} left, {ended['stuck']} stuck",
        f"- Thresholds crossed per run: {report['crossed_mean']} of {report['road_length']} on "
        f"average; members lost per run: {report['lost_mean']}",
        "- Runs reaching each threshold: " + ", ".join(
            f"{i + 1}: {n}" for i, n in enumerate(report["reached"][:-1])),
        f"- Tellings: {report['tellings']}; untold: {report['untold']}; "
        f"retold: {report['retold']}",
        f"- Spend: {report['spend']['calls']} calls, ${report['spend']['dollars']:.4f}",
        _actions_line(report["actions"]),
        "",
        "| Threshold | Gained | Lost | Stayed behind |",
        "|---|---|---|---|",
        *(f"| {t['index'] + 1} | {t['gained']} | {t['lost']} | {t['stayed_behind']} |"
          for t in report["per_threshold"]),
        "",
    ]
    refused = report["refused"]
    lines.append("Refused Set outs: " + ("none" if not refused else "; ".join(
        f"{problem} ({count})" for problem, count in refused.items())))
    violations = report["violations"]
    lines.append("Violations: " + ("none" if not violations else ""))
    lines += [f"- {v}" for v in violations]
    path = out / "summary.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _actions_line(actions: View) -> str:
    refused = actions["refused"]
    return (f"- Resting places: {actions['trade']} trades, {actions['recon']} recons, "
            f"{actions['tend']} tends, {actions['learn']} learns; items paid "
            f"{actions['items_paid']}, gained {actions['items_gained']}; "
            f"{actions['exchange']} exchanges; refused: " + ("none" if not refused else "; ".join(
                f"{problem} ({count})" for problem, count in refused.items())))


def model_factory(judge: str, relay_port: int | None) -> ModelFor:
    from narrative_rogue.api.stand_ins import rehearsal

    if judge == "rehearsal":
        return partial(rehearsal, pause_s=0)
    if judge == "haiku":
        import sys

        from narrative_rogue.engine.claude_cli import ClaudeCliChatModel

        if relay_port is None:
            raise ValueError("the Haiku judge needs the launcher's relay")
        command = (sys.executable, "-B", str(Path(__file__).with_name("relay_client.py")),
                   str(relay_port))
        return lambda encounter, seed: ClaudeCliChatModel(command=command)
    raise ValueError(f"unknown judge {judge!r}")


def main(args: argparse.Namespace) -> int:
    import asyncio

    from narrative_rogue.logging import setup_logging

    setup_logging("WARNING")
    out = args.out.resolve()
    report = asyncio.run(play(
        out, runs=args.runs, seed=args.seed, style=args.player, crew=args.crew,
        model_for=model_factory(args.judge, args.relay_port), episodes=args.episodes,
        judge=args.judge,
    ))
    summary = write_report(out, report)
    print(summary.read_text(encoding="utf-8"))
    return 1 if report["violations"] else 0
