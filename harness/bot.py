"""The bot that plays: it sees only what the player sees (the catalogue and the run view the API
sends) and fills the starting pick, what it does before each threshold, and each Set out, in one
of a few styles.

- random: anything the rules allow, drawn evenly; at a resting place, any offered actions, how
  many drawn; exchanges by chance.
- bold: as many forward as may go, each with their item, a rite and one custom; at a resting
  place it takes recon, then learns, then trades; it fills empty hands with the spares left.
- cautious: the freshest member alone with their item, no rite, no customs; at a resting place
  it tends, then takes recon, and nothing else.
- mixed: each run plays one of the three, drawn by the run's seed.

At an open resting place each style takes up to the actions the visit has left. Where an action
costs an item the bot pays by its own simple rule, since the game leaves the choice to the player
(ADR-0038): the first spare, else the item of the first walker in crew order who holds one, naming
them as the payer; it passes the action over once nothing is held. A tend of one names a wounded
walker and their wound, a learn a rite or custom the crew do not know. Every
style swears only rites and customs the run says the crew know, and sends no item forward twice:
a member whose item one already forward carries goes without it. The requests before a threshold
are planned at once, each legal given the ones before it; none at all is legal.

The game's own rules are the authority: a request or Set out it refuses is recorded by the
simulator, and after a refused Set out the bot tries `fallback`, the plainest legal one.
"""

from __future__ import annotations

import random
from typing import Any

PLAYERS = ("random", "bold", "cautious")
STYLES = (*PLAYERS, "mixed")
CREW_SIZE = 5
MAX_FORWARD = 3
MAX_CUSTOMS = 1
_FRESHNESS = {"fresh": 0, "wounded": 1}
# The kinds of resting-place action each deliberate style takes, in the order it takes them.
_KINDS_IN_ORDER = {"cautious": ("tend", "recon"), "bold": ("recon", "learn", "trade")}

View = dict[str, Any]


def player_for_run(style: str, rng: random.Random) -> str:
    return rng.choice(PLAYERS) if style == "mixed" else style


def starting_crew(catalogue: View, rng: random.Random) -> list[str]:
    return rng.sample([member["id"] for member in catalogue["crew"]], CREW_SIZE)


def _walking(run: View) -> list[View]:
    return [member for member in run["crew"] if member["status"] != "lost"]


def _ids(pieces: list[View]) -> list[str]:
    return [piece["id"] for piece in pieces]


def _forward(
    member: View, stance: str | None, carry: bool, carried: set[str] | None = None
) -> View:
    """One member forward, carrying their item if `carry` and they hold one that no member
    already forward carries (`carried`, which this adds to): the game refuses a Set out that
    sends two of the same item forward."""
    item = member["item"]
    carried = set() if carried is None else carried
    carries = False
    if carry and item is not None and item not in carried:
        carries = True
        carried.add(item)
    return {"member": member["member"], "stance": stance, "carries_item": carries}


def set_out(player: str, run: View, catalogue: View, rng: random.Random) -> View:
    walking = _walking(run)
    stances = [None, *_ids(catalogue["stances"])]
    rites = list(run["rites"])
    customs = list(run["customs"])
    carried: set[str] = set()
    if player == "bold":
        chosen = rng.sample(walking, min(MAX_FORWARD, len(walking)))
        return {
            "forward": [_forward(m, rng.choice(stances), True, carried) for m in chosen],
            "rite": rng.choice(rites) if rites else None,
            "customs": rng.sample(customs, min(MAX_CUSTOMS, len(customs))),
        }
    if player == "cautious":
        freshest = min(walking, key=lambda m: _FRESHNESS.get(m["status"], 3))
        return {"forward": [_forward(freshest, rng.choice(stances), True)], "rite": None,
                "customs": []}
    if player == "random":
        chosen = rng.sample(walking, rng.randint(1, min(MAX_FORWARD, len(walking))))
        return {
            "forward": [_forward(m, rng.choice(stances), rng.random() < 0.5, carried)
                        for m in chosen],
            "rite": rng.choice([None, *rites]),
            "customs": rng.sample(customs, rng.randint(0, min(MAX_CUSTOMS, len(customs)))),
        }
    raise ValueError(f"unknown player {player!r}")


def fallback(run: View, catalogue: View) -> View:
    """The plainest Set out: the first who walks, no stance, nothing carried."""
    first = _walking(run)[0]
    return {"forward": [_forward(first, None, False)], "rite": None,
            "customs": []}


# A request before Set out: the route under the run (`rest/action` or `exchange`) and its body.
Request = tuple[str, View]


class _Plan:
    """The run as the bot's planned requests leave it, so each next one is legal: the actions
    the resting place still offers and how many the visit has left, the spares, the wounds
    walkers hold, the rites and customs known, and who holds what."""

    def __init__(self, run: View) -> None:
        rest: View = run.get("rest") or {"closed": True}
        self.offered = [] if rest["closed"] else [a for a in rest["actions"] if not a["taken"]]
        self.left = 0 if rest["closed"] else rest["actions_left"]
        self.walking = [m["member"] for m in _walking(run)]
        self.wounds = {m["member"]: [w["id"] for w in m["wounds"]] for m in _walking(run)
                       if m["wounds"]}
        self.held = {m["member"]: m["item"] for m in _walking(run)}
        self.spares = list(run["spares"])
        self.known = set(run["rites"]) | set(run["customs"])

    def take(self, action: View, rng: random.Random | None = None) -> Request | None:
        """Take `action` if the visit allows it now, its picks drawn by `rng` or else the first
        that fit; None when no action is left, nothing held pays for it, nobody is wounded for a
        tend, or the crew know everything a learn teaches."""
        effect = action["effect"]
        if self.left <= 0 or (action["cost"] and not self._can_pay()):
            return None
        body: View = {"action": action["id"], "paid": None}
        if effect["kind"] == "tend":
            if not self.wounds:
                return None
            body |= self._tend(effect["scope"], rng)
        elif effect["kind"] == "learn":
            unknown = [piece for piece in effect["teaches"] if piece not in self.known]
            if not unknown:
                return None
            body["learned"] = rng.choice(unknown) if rng else unknown[0]
            self.known.add(body["learned"])
        if action["cost"]:
            body |= self._pay()
        if effect["kind"] == "trade":
            self.spares += effect["gains"]
        self.left -= 1
        return "rest/action", body

    def _can_pay(self) -> bool:
        return bool(self.spares) or any(item is not None for item in self.held.values())

    def _pay(self) -> View:
        """The bot's own rule for what pays (the game leaves it to the player, ADR-0038): the
        first spare, else the item of the first walker in crew order who holds one, named as the
        payer, whose hand then empties in the plan."""
        if self.spares:
            return {"paid": self.spares.pop(0)}
        payer = next(member for member in self.walking if self.held[member] is not None)
        paid, self.held[payer] = self.held[payer], None
        return {"paid": paid, "payer": payer}

    def _tend(self, scope: str, rng: random.Random | None) -> View:
        """The picks a tend needs, and the wounds it closes taken off the plan."""
        if scope == "all":
            self.wounds.clear()
            return {}
        patient = rng.choice(list(self.wounds)) if rng else next(iter(self.wounds))
        wound = self.wounds[patient].pop(0)
        if not self.wounds[patient]:
            del self.wounds[patient]
        return {"patient": patient, "wound": wound}

    def take_spare(self, member: str) -> Request | None:
        """An empty hand takes the first spare."""
        if self.held[member] is not None or not self.spares:
            return None
        self.held[member] = self.spares.pop(0)
        return "exchange", {"member": member, "item": self.held[member]}

    def put_down(self, member: str) -> Request | None:
        if self.held[member] is None:
            return None
        self.spares.append(self.held[member])
        self.held[member] = None
        return "exchange", {"member": member, "item": None}


def prepare(player: str, run: View, rng: random.Random) -> list[Request]:
    """The requests before the threshold's first Set out, in order: the actions taken at an open
    resting place, then the exchanges."""
    if player not in PLAYERS:
        raise ValueError(f"unknown player {player!r}")
    if run.get("next") is None:
        return []
    plan = _Plan(run)
    requests = _at_rest(player, plan, rng) + _exchanges(player, plan, rng)
    return [request for request in requests if request is not None]


def _at_rest(player: str, plan: _Plan, rng: random.Random) -> list[Request | None]:
    if player == "random":
        offered = list(plan.offered)
        rng.shuffle(offered)
        wanted = rng.randint(0, plan.left)
        requests: list[Request | None] = []
        for action in offered:
            if len(requests) == wanted:
                break
            request = plan.take(action, rng)
            if request is not None:
                requests.append(request)
        return requests
    kinds = _KINDS_IN_ORDER[player]
    ranked = sorted((a for a in plan.offered if a["effect"]["kind"] in kinds),
                    key=lambda action: kinds.index(action["effect"]["kind"]))
    return [plan.take(action) for action in ranked]


def _exchanges(player: str, plan: _Plan, rng: random.Random) -> list[Request | None]:
    if player == "bold":
        return [plan.take_spare(member) for member in plan.walking]
    if player == "random":
        return [plan.take_spare(member) or plan.put_down(member) for member in plan.walking
                if rng.random() < 0.3]
    return []
