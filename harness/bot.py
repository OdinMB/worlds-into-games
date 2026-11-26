"""The bot that plays: it sees only what the player sees (the catalogue and the run view the API
sends) and fills the starting pick, each night and each Set out from it, in one of a few styles.

- random: anything the rules allow, drawn evenly; at the night, each job and exchange by chance.
- bold: as many forward as may go, each with their item, a rite and two customs; at the night it
  scouts every face-down part it can, tends a wound if a slot is left, and fills empty hands.
- cautious: the freshest member alone with their item, no rite, no customs; at the night it
  tends first and keeps that freshest member off every job.
- mixed: each run plays one of the three, drawn by the run's seed.

Every style asks one walking member what they remember while a part is face-down. A night's
requests are planned at its start, each legal given the ones before it; an empty night is legal.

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
MAX_CUSTOMS = 2
_FRESHNESS = {"fresh": 0, "weary": 1, "wounded": 2}

View = dict[str, Any]


def player_for_run(style: str, rng: random.Random) -> str:
    return rng.choice(PLAYERS) if style == "mixed" else style


def starting_crew(catalogue: View, rng: random.Random) -> list[str]:
    return rng.sample([member["id"] for member in catalogue["crew"]], CREW_SIZE)


def _walking(run: View) -> list[View]:
    return [member for member in run["crew"] if member["status"] != "lost"]


def _ids(pieces: list[View]) -> list[str]:
    return [piece["id"] for piece in pieces]


def _forward(member: View, stance: str, carry: bool) -> View:
    return {"member": member["member"], "stance": stance,
            "carries_item": carry and member["item"] is not None}


def set_out(player: str, run: View, catalogue: View, rng: random.Random) -> View:
    walking = _walking(run)
    stances = _ids(catalogue["stances"])
    rites = _ids(catalogue["rites"])
    customs = _ids(catalogue["customs"])
    if player == "bold":
        chosen = rng.sample(walking, min(MAX_FORWARD, len(walking)))
        return {
            "forward": [_forward(m, rng.choice(stances), True) for m in chosen],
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
            "forward": [_forward(m, rng.choice(stances), rng.random() < 0.5) for m in chosen],
            "rite": rng.choice([None, *rites]),
            "customs": rng.sample(customs, rng.randint(0, min(MAX_CUSTOMS, len(customs)))),
        }
    raise ValueError(f"unknown player {player!r}")


def fallback(run: View, catalogue: View) -> View:
    """The plainest Set out: the first who walks, the first stance, nothing carried."""
    first = _walking(run)[0]
    return {"forward": [_forward(first, catalogue["stances"][0]["id"], False)], "rite": None,
            "customs": []}


Request = tuple[str, View]


class _Night:
    """The night as the bot's planned requests leave it, so each next one is legal: slots left,
    who is on a job, the parts face-down, the spares, the good words and who holds what."""

    def __init__(self, run: View) -> None:
        night = run["night"]
        self.walking = [m["member"] for m in _walking(run)]
        self.wounds = {m["member"]: [w["id"] for w in m["wounds"]] for m in _walking(run)
                       if m["wounds"]}
        self.held = {m["member"]: m["item"] for m in _walking(run)}
        self.slots = night["jobs_left"]
        self.waivers = night["waivers_left"]
        self.face_down = [part["slot"] for part in run["next"]["face_down"]]
        self.spares = list(run["spares"])
        self.busy: set[str] = set()

    def free(self, *, whole: bool, keep: str | None = None) -> list[str]:
        """Walking members on no job (only the unwounded for `whole`), never `keep`."""
        return [m for m in self.walking if m not in self.busy and m != keep
                and not (whole and m in self.wounds)]

    def scout(self, member: str, part: str) -> Request:
        self.slots -= 1
        self.busy.add(member)
        self.face_down.remove(part)
        return "job", {"kind": "scout", "member": member, "part": part}

    def tend(self, patient: str, *, keep: str | None = None,
             rng: random.Random | None = None) -> Request | None:
        """Tend the patient's first wound, by themselves if free, else by a whole member, paid
        with a good word or the first spare; None when no slot, worker or payment allows."""
        workers = [patient] if patient in self.free(whole=False, keep=keep) else \
            self.free(whole=True, keep=keep)
        if self.slots <= 0 or not workers or not (self.waivers or self.spares):
            return None
        worker = rng.choice(workers) if rng else workers[0]
        item = None
        if self.waivers:
            self.waivers -= 1
        else:
            item = self.spares.pop(0)
        self.slots -= 1
        self.busy.add(worker)
        wound = self.wounds.pop(patient)[0]
        return "job", {"kind": "tend", "member": worker, "patient": patient, "wound": wound,
                       "item": item}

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


def night(player: str, run: View, catalogue: View, rng: random.Random) -> list[Request]:
    """The night's requests in order, as (action, body): `job`, `ask` or `exchange`."""
    if run.get("night") is None or run.get("next") is None:
        return []
    plan = _Night(run)
    requests: list[Request | None] = []
    if plan.face_down and plan.walking:
        requests.append(("ask", {"member": rng.choice(plan.walking)}))
    if player == "bold":
        for part in list(plan.face_down):
            whole = plan.free(whole=True)
            if plan.slots > 0 and whole:
                requests.append(plan.scout(rng.choice(whole), part))
        requests += [plan.tend(patient) for patient in list(plan.wounds)]
        requests += [plan.take_spare(member) for member in plan.walking]
    elif player == "cautious":
        walking = _walking(run)
        keep = min(walking, key=lambda m: _FRESHNESS.get(m["status"], 3))["member"] if walking \
            else None
        requests += [plan.tend(patient, keep=keep) for patient in list(plan.wounds)
                     if patient != keep]
        for part in list(plan.face_down):
            whole = plan.free(whole=True, keep=keep)
            if plan.slots > 0 and whole:
                requests.append(plan.scout(whole[0], part))
    elif player == "random":
        for part in list(plan.face_down):
            whole = plan.free(whole=True)
            if plan.slots > 0 and whole and rng.random() < 0.5:
                requests.append(plan.scout(rng.choice(whole), part))
        requests += [plan.tend(patient, rng=rng) for patient in list(plan.wounds)
                     if rng.random() < 0.5]
        for member in plan.walking:
            if rng.random() < 0.3:
                requests.append(plan.take_spare(member) or plan.put_down(member))
    else:
        raise ValueError(f"unknown player {player!r}")
    return [request for request in requests if request is not None]
