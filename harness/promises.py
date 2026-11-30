"""The game's promises a simulated road checks, read off the API's own answers as a player sees
them: the telling stream (a told story has three steps, each with a beat and its step-end, and
moves the run on by one) and the resting places (a recon reveals something new, a visit takes
three actions at most). Each check returns what a player would see as broken; none means kept.
"""

from __future__ import annotations

from typing import Any

View = dict[str, Any]

# Actions one visit to a resting place allows, the game's rule as the player reads it.
ACTIONS_PER_REST = 3


def telling_problems(events: list[tuple[str, View]], before: View) -> list[str]:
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


def offered(run: View, action_id: str) -> View | None:
    """The action `action_id` of the resting place the run stands at, as the view shows it."""
    rest = run.get("rest")
    return next((a for a in rest["actions"] if a["id"] == action_id), None) if rest else None


def _found(run: View) -> int:
    """How many parts face-up and clues heard the view shows of the road ahead."""
    known = ([run["next"]] if run.get("next") else []) + list(run.get("ahead", []))
    return sum(len(threshold["face_up"]) + len(threshold["clues"]) for threshold in known)


def action_problems(request: tuple[str, View], before: View, after: View) -> list[str]:
    """What a player would see as broken after one request before Set out the game took."""
    route, body = request
    if route != "rest/action":
        return []
    problems = []
    action = offered(before, body["action"])
    if action is not None and action["effect"]["kind"] == "recon" and \
            _found(after) <= _found(before):
        problems.append(f"the recon {body['action']!r} revealed nothing new")
    taken = sum(a["taken"] for a in after["rest"]["actions"]) if after.get("rest") else 0
    if taken > ACTIONS_PER_REST:
        problems.append(f"a visit has {taken} actions taken; {ACTIONS_PER_REST} at most")
    return problems
