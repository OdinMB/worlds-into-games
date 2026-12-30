"""Sample answers of the run routes, written as TypeScript for the client's type check
(`client/src/testing/serverSamples.ts`): its types in `client/src/api/types.ts` are kept by hand,
and a sample that no longer fits them fails `npm run client:typecheck`.

The answers come from whole roads played through the routes on the rehearsal arbiter, in the world
`npm run world -- new` writes, so that no change to a shipped world's texts touches the file. Of
all the answers, a few are written that together show every case the others do (`shape_cover`)."""

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from tests.api_support import Api, carrier, events, serving, worlds_of
from tests.shape_cover import cases_in, cases_of
from worlds_into_games.api.rehearsal import rehearsal
from worlds_into_games.api.tellings import Tellings
from worlds_into_games.api.views import PastView, RunView
from worlds_into_games.api.views.telling import (
    BeatView,
    StepEndView,
    StepView,
    ToldView,
    UntoldView,
)
from worlds_into_games.arbiter import Encounter
from worlds_into_games.content.models import SLOT_NAMES, Challenge
from worlds_into_games.run.playable import playable_content
from worlds_into_games.run.state import (
    FaceUp,
    KnownClue,
    LearnTaken,
    ReconTaken,
    RestStop,
    RunEnd,
    RunState,
    TendTaken,
    TradeTaken,
)
from worlds_into_games.world_kit.scaffold import new_world

__all__ = ["Samples", "played"]

_WORLD = "samples"
_SEED = 1
# Stands for every run's random id, so the file is the same each time it is written.
_RUN_ID = "0" * 32
_EVENTS: dict[str, type[BaseModel]] = {
    "step": StepView,
    "beat": BeatView,
    "step-end": StepEndView,
    "told": ToldView,
    "untold": UntoldView,
}

_HEAD = """\
// Generated: what the server answers, held to the types the client keeps by hand (../api/types.ts).
// Never edit it: server/tests/test_api_samples.py says when it is behind and how to write it. Where
// a sample does not fit its type, the type is behind the server.

import type {
  ExchangeRequest,
  NewRunRequest,
  PastView,
  RestActionRequest,
  RunView,
  SetOutRequest,
  TellingEvent,
} from '../api/types'

/** The shapes `problemsOf` in ../api/client.ts reads. */
type Refusal = { problems: string[] } | { detail: string | Invalid[] }
type Invalid = { msg: string } & Record<string, unknown>
"""


# The type each list of samples is held to, by the name it is exported under.
_TYPES = {
    "runs": "RunView",
    "tellingEvents": "TellingEvent",
    "pasts": "PastView",
    "refusals": "Refusal",
    "newRuns": "NewRunRequest",
    "setOuts": "SetOutRequest",
    "restActions": "RestActionRequest",
    "exchanges": "ExchangeRequest",
}


@dataclass
class Samples:
    """What was asked and answered, each with the list it belongs to and the cases it shows."""

    seen: list[tuple[str, set[str], Any]] = field(default_factory=list)

    def add(self, name: str, cases: set[str], sample: Any) -> None:
        self.seen.append((name, cases, sample))

    def missing(self) -> set[str]:
        """The cases the routes' answers have and none of these shows."""
        models = (RunView, PastView, *_EVENTS.values())
        shown = set().union(*(cases for _, cases, _ in self.seen))
        return set().union(*map(cases_of, models)) - shown

    def typescript(self) -> str:
        chosen: dict[str, list[Any]] = {name: [] for name in _TYPES}
        for name, sample in self._fewest():
            chosen[name].append(sample)
        parts = [
            f"export const {name} = {json.dumps(samples, ensure_ascii=False, indent=2)} "
            f"satisfies {_TYPES[name]}[]\n"
            for name, samples in chosen.items()
        ]
        return "\n".join([_HEAD, *parts])

    def _fewest(self) -> Iterator[tuple[str, Any]]:
        """Few samples that show every case all of them do: always the one with most still to
        show, the earliest of equals."""
        left = set().union(*(cases for _, cases, _ in self.seen))
        while left:
            name, cases, sample = max(self.seen, key=lambda each: len(each[1] & left))
            left -= cases
            yield name, sample


@dataclass
class _Player:
    """Plays through the routes and keeps what they answer, and what they were asked."""

    api: Api
    samples: Samples

    async def post(self, name: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        """Ask a route for something it grants; the run it answers with."""
        reply = await self.api.client.post(path, json=body)
        assert reply.is_success, reply.text
        cases = {f"{name}.{key}: {'null' if said is None else 'set'}" for key, said in body.items()}
        self.samples.add(name, cases, body)
        return self.run(reply.json())

    def run(self, answer: dict[str, Any]) -> dict[str, Any]:
        self.samples.add("runs", cases_in(RunView, answer), {**answer, "id": _RUN_ID})
        return answer

    async def read(self, run_id: str) -> dict[str, Any]:
        return self.run((await self.api.client.get(f"/api/runs/{run_id}")).json())

    async def as_if(self, run: dict[str, Any], **changed: Any) -> dict[str, Any]:
        """The run read again after something the rehearsal would leave to chance."""
        state: RunState = self.api.store.load(run["id"])
        self.api.store.save(state.model_copy(update=changed))
        return await self.read(run["id"])

    async def start(self) -> dict[str, Any]:
        crew = [f"member-{n}" for n in range(1, 6)]
        return await self.post("newRuns", "/api/runs", {"crew": crew})

    async def set_out(self, run: dict[str, Any], *members: str) -> dict[str, Any]:
        """Set out and hear the whole telling; the run after it."""
        held = {member["member"]: member["item"] for member in run["crew"]}
        await self.post(
            "setOuts",
            f"/api/runs/{run['id']}/set-out?position={run['position']}",
            {
                "forward": [
                    {"member": m, "stance": "lead", "carries_item": held[m] is not None}
                    for m in members
                ],
                "rite": next(iter(run["rites"]), None),
                "customs": run["customs"][:1],
            },
        )
        for _, name, data in events(await self.api.follow(run["id"])):
            if "run" in data:
                data["run"]["id"] = _RUN_ID
            cases = {f"event: {name}"}
            if name in _EVENTS:
                cases |= cases_in(_EVENTS[name], data)
            self.samples.add("tellingEvents", cases, {"name": name, "data": data})
        return await self.read(run["id"])

    async def rest(self, run: dict[str, Any]) -> dict[str, Any]:
        """Put an item down, then take three actions, a recon and the kinds no visit took yet
        first, each paid with a spare while there is one."""
        address = f"/api/runs/{run['id']}"
        holder = carrier(run)
        assert holder is not None
        body = {"member": holder["member"], "item": None}
        run = await self.post("exchanges", f"{address}/exchange", body)
        taken = {line["kind"] for h in run["history"] if h["rest"] for line in h["rest"]["taken"]}

        def later(action: dict[str, Any]) -> bool:
            return action["effect"]["kind"] in taken - {"recon"}

        for action in sorted(run["rest"]["actions"], key=later)[: run["rest"]["actions_left"]]:
            effect = action["effect"]
            body = dict.fromkeys(("paid", "payer", "patient", "wound", "learned"))
            if action["cost"] and run["spares"]:
                body["paid"] = run["spares"][0]
            elif action["cost"]:
                payer = carrier(run)
                assert payer is not None
                body |= {"paid": payer["item"], "payer": payer["member"]}
            if effect["kind"] == "tend" and effect["scope"] == "one":
                hurt = next(m for m in run["crew"] if m["wounds"] and m["status"] != "lost")
                body |= {"patient": hurt["member"], "wound": hurt["wounds"][0]["id"]}
            if effect["kind"] == "learn":
                known = {*run["rites"], *run["customs"]}
                body["learned"] = next(id_ for id_ in effect["teaches"] if id_ not in known)
            body = {"action": action["id"], **body}
            run = await self.post("restActions", f"{address}/rest/action", body)
        return run


async def played(folder: Path) -> Samples:
    """The samples, from roads played in a new world in `folder`."""
    new_world(folder, _WORLD)
    content = playable_content(folder, _WORLD)
    samples = Samples()
    async with serving(folder / "runs", content, seed=_SEED) as api:
        player = _Player(api, samples)
        await _refusals(player)
        await _a_whole_road(player)
        await _what_the_road_left_out(player)
        await _a_story_never_told(player)
        await _the_other_ends(player)
    return samples


async def _refusals(player: _Player) -> None:
    """One of each shape a refusal has: the rules', the routes' and FastAPI's."""
    client = player.api.client
    for reply in (
        await client.post("/api/runs", json={}),
        await client.get(f"/api/runs/{_RUN_ID}"),
        await client.post("/api/runs", json={"crew": 5}),
    ):
        assert reply.is_client_error
        said = reply.json()
        cases = {f"refusal: {key} {type(value).__name__}" for key, value in said.items()}
        player.samples.add("refusals", cases, said)


async def _a_whole_road(player: _Player) -> None:
    run = await player.start()
    first, second, *_ = crew = player.api.store.load(run["id"]).crew
    hurt = first.model_copy(update={"wounds": ("wound-1",)})
    healed = second.model_copy(update={"scars": ("wound-2-scar",)})
    run = await player.as_if(run, crew=(hurt, healed, *crew[2:]))
    while run["end"] is None:
        position = run["position"]
        if run["rest"] is not None:
            run = await player.rest(run)
        # The two with the fewest wounds, so the road is walked to its end.
        walking = [m for m in run["crew"] if m["status"] != "lost"]
        ahead = sorted(walking, key=lambda m: len(m["wounds"]))[:2]
        run = await player.set_out(run, *(m["member"] for m in ahead))
        past = (await player.api.past(run["id"], position)).json()
        player.samples.add("pasts", cases_in(PastView, past), past)


async def _what_the_road_left_out(player: _Player) -> None:
    """A run past its first encounter whose record holds what the rehearsal does not bring about:
    a member left behind there, an item given to it, a visit whose actions cost nothing, and an
    encounter the world has no more; with every part of the next one found out, and a hint heard
    of the one after."""
    run = await player.set_out(await player.start(), "member-1")
    state = player.api.store.load(run["id"])
    world = next(iter(player.api.app.state.worlds.values()))
    places = {a.effect.kind: a.id for p in world.resting_places.values() for a in p.actions}
    record = state.history[0]
    judged = record.episode.judgement.model_copy(update={"spent_on_ask": ("item-1",)})
    visit = RestStop(
        place="place-1",
        taken=(
            TradeTaken(action=places["trade"]),
            TendTaken(action=places["tend"], healed=(("member-2", "wound-1"),)),
            LearnTaken(action=places["learn"], learned="rite-1"),
            ReconTaken(action=places["recon"]),
        ),
    )
    changed = {
        "challenge": "an-older-one",
        "rest": visit,
        "episode": record.episode.model_copy(update={"judgement": judged}),
        "items_gone": ("item-1",),
        "members_lost": ("member-5",),
    }
    ahead = world.challenges[state.road[2].challenge]
    *walking, last = state.crew
    await player.as_if(
        run,
        crew=(*walking, last.model_copy(update={"lost_at": 0})),
        history=(record.model_copy(update=changed),),
        face_up=tuple(FaceUp(threshold=1, part=p, action=places["recon"]) for p in SLOT_NAMES),
        clues=(KnownClue(threshold=2, clue=_a_clue_of(ahead), action=places["recon"]),),
    )


def _a_clue_of(challenge: Challenge) -> str:
    return challenge.asks.variants[0].clues[0].id


async def _a_story_never_told(player: _Player) -> None:
    """Every attempt fails after its first step was shown."""

    def failing(encounter: Encounter, seed: str) -> Any:
        model = rehearsal(encounter, seed, pause_s=0)
        return model.model_copy(update={"fault": "invented_id"})

    api = player.api
    worlds = worlds_of(*api.app.state.worlds.values())
    api.tell_with(tellings := Tellings(api.store, worlds, failing, retry_pauses=()))
    try:
        await player.set_out(await player.start(), "member-1")
    finally:
        await tellings.close()


async def _the_other_ends(player: _Player) -> None:
    drawn = await player.post("newRuns", "/api/runs", {"randomize": True})
    player.run((await player.api.end(drawn["id"])).json())
    run = await player.start()
    crew = player.api.store.load(run["id"]).crew
    lost = tuple(member.model_copy(update={"lost_at": 0}) for member in crew[:3])
    await player.as_if(run, crew=(*lost, *crew[3:]), ended=RunEnd(reason="too-few-walk", at=0))
