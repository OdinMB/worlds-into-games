"""Plays for the sample answers of the run routes that the client's types are held to
(`sample_file`): whole roads through the routes on the rehearsal arbiter, in the world
`npm run world -- new` writes, so that no change to a shipped world's texts touches the file."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tests.api_support import Api, carrier, events, paying, serving, worlds_of
from tests.sample_file import EVENTS, Samples
from tests.shape_cover import cases_in
from worlds_into_games.api.rehearsal import rehearsal
from worlds_into_games.api.tellings import Tellings
from worlds_into_games.api.views import PastView, RunView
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

__all__ = ["played"]

_WORLD = "samples"
_SEED = 1
# Stands for every run's random id, so the file is the same each time it is written.
_RUN_ID = "0" * 32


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
            model = EVENTS[name]
            cases = {f"event: {name}"} | (cases_in(model, data) if model else set())
            self.samples.add("tellingEvents", cases, {"name": name, "data": data})
        return await self.read(run["id"])

    async def rest(self, run: dict[str, Any]) -> dict[str, Any]:
        """Put an item down, then take three actions, a recon and the kinds no visit took yet
        first, each paid with a spare while there is one."""
        address = f"/api/runs/{run['id']}"
        holder = carrier(run)
        assert holder is not None
        body: dict[str, Any] = {"member": holder["member"], "item": None}
        run = await self.post("exchanges", f"{address}/exchange", body)
        taken = {line["kind"] for h in run["history"] if h["rest"] for line in h["rest"]["taken"]}

        def later(action: dict[str, Any]) -> bool:
            return action["effect"]["kind"] in taken - {"recon"}

        for action in sorted(run["rest"]["actions"], key=later)[: run["rest"]["actions_left"]]:
            effect = action["effect"]
            body = dict.fromkeys(("action", "paid", "payer", "patient", "wound", "learned"))
            if action["cost"] and run["spares"]:
                body |= {"action": action["id"], "paid": run["spares"][0]}
            else:
                body |= paying(action, run)
            if effect["kind"] == "tend" and effect["scope"] == "one":
                hurt = next(m for m in run["crew"] if m["wounds"] and m["status"] != "lost")
                body |= {"patient": hurt["member"], "wound": hurt["wounds"][0]["id"]}
            if effect["kind"] == "learn":
                known = {*run["rites"], *run["customs"]}
                body["learned"] = next(id_ for id_ in effect["teaches"] if id_ not in known)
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
