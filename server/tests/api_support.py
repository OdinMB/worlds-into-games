"""Shared builders for the run routes' tests: the content with a test lookout, a seed whose road
suits the leak tests, the `Api` client over the app with its run store and tellings (`serving`,
which the `api` fixture in `conftest.py` starts on that content), a hold on tellings before their
first call, and readers of the run view and the telling's events."""

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from tests.run_support import five, shipped_content
from worlds_into_games.alerts.kinds import AlertKind
from worlds_into_games.api import tellings as tellings_module
from worlds_into_games.api.app import AppParts, create_app
from worlds_into_games.api.rehearsal import rehearsal
from worlds_into_games.api.tellings import Tellings
from worlds_into_games.content.library import Content
from worlds_into_games.content.models import (
    LearnEffect,
    Picture,
    ReconEffect,
    RestAction,
    RestEffect,
    RestingPlace,
    TradeEffect,
)
from worlds_into_games.run.file_store import FileRunStore
from worlds_into_games.run.roll import new_run
from worlds_into_games.run.state import RestStop
from worlds_into_games.run.store import RunStore
from worlds_into_games.settings import load_settings


def _action(action_id: str, effect: RestEffect, cost: int) -> RestAction:
    fields = {"name": f"Name of {action_id}", "description": f"About {action_id}.", "cost": cost}
    return RestAction.model_validate({"id": action_id, **fields, "effect": effect})


# One of the shipped places re-described, so the tests do not hang on how the shipped places are
# written: it turns a part face-up and hears a clue on each threshold within reach, both reaching
# past the next.
LOOKOUT = RestingPlace(
    id="kept-well",
    name="The Test Lookout",
    description="A lookout for tests.",
    picture=Picture(id="place.kept-well", description="A lookout for tests."),
    actions=(
        _action("test-part", ReconEffect(reveals="part", ahead=2), cost=0),
        _action("test-clue", ReconEffect(reveals="clue", ahead=3), cost=1),
        _action("test-trade", TradeEffect(gains=("palm-rope", "acacia-gum")), cost=1),
        _action("test-learn", LearnEffect(teaches=("silent-hour", "no-true-names")), cost=1),
    ),
)
CONTENT = shipped_content().with_replaced([LOOKOUT])


def worlds_of(*contents: Content) -> dict[str, Content]:
    """The worlds of a server that holds these, the first being the one it starts runs in."""
    return {content.setting.name: content for content in contents}


WORLDS = worlds_of(CONTENT)
# The spend cap per run the tests' app answers with.
CAP = 0.10


def _suits_the_leak_test(seed: int) -> bool:
    road = new_run(CONTENT, seed=seed, crew=five()).road
    return all(threshold.rumours for threshold in road[:2]) and road[3].rest == LOOKOUT.id


# A seed whose first two thresholds each have a rumour heard, so the leak test sees one before
# and one after the first crossing, and whose resting place before threshold 3 is the lookout,
# so it sees a part and a clue of a later threshold revealed.
SEED = next(seed for seed in range(1000) if _suits_the_leak_test(seed))


class RecordedAlerts:
    """Stands where the owner's alerts would: keeps what each call said, in order, and sends
    nothing."""

    def __init__(self) -> None:
        self.heard: list[tuple[str, AlertKind]] = []

    def notify(self, kind: AlertKind) -> None:
        self.heard.append(("notify", kind))

    def recovered(self, kind: AlertKind) -> None:
        self.heard.append(("recovered", kind))

    async def close(self) -> None:
        pass


@dataclass
class Api:
    client: httpx.AsyncClient
    app: FastAPI
    store: RunStore
    tellings: Tellings
    alerts: RecordedAlerts

    def tell_with(self, tellings: Tellings) -> None:
        """Tell from now on with `tellings`, which the caller closes."""
        self.app.state.tellings = tellings

    async def start(
        self, body: dict[str, Any] | None = None, *, world: str | None = None
    ) -> dict[str, Any]:
        """Start a run, in `world` where a page names one, by default with its first five."""
        params = {} if world is None else {"world": world}
        worlds: dict[str, Content] = self.app.state.worlds
        roster = worlds[world or next(iter(worlds))].crew
        response = await self.client.post(
            "/api/runs", params=params, json=body or {"crew": list(roster)[:5]}
        )
        assert response.status_code == 201, response.text
        return response.json()

    async def set_out(self, run: dict[str, Any], *members: str) -> httpx.Response:
        """Set out as a page showing `run` does, everyone in the first stance of its world."""
        held = {member["member"]: member["item"] for member in run["crew"]}
        chosen = members or (run["crew"][0]["member"],)
        worlds: dict[str, Content] = self.app.state.worlds
        # Told by its crew: a test may be holding the store's calls.
        content = next(each for each in worlds.values() if run["crew"][0]["member"] in each.crew)
        stance = next(iter(content.stances))
        body = {
            "forward": [
                {"member": member, "stance": stance, "carries_item": held[member] is not None}
                for member in chosen
            ]
        }
        return await self.client.post(
            f"/api/runs/{run['id']}/set-out", params={"position": run["position"]}, json=body
        )

    async def follow(self, run_id: str, last_event_id: int | None = None) -> httpx.Response:
        headers = {"Last-Event-ID": str(last_event_id)} if last_event_id is not None else {}
        return await self.client.get(f"/api/runs/{run_id}/telling", headers=headers)

    async def act(self, run_id: str, body: dict[str, Any]) -> httpx.Response:
        return await self.client.post(f"/api/runs/{run_id}/rest/action", json=body)

    async def exchange(self, run_id: str, body: dict[str, Any]) -> httpx.Response:
        return await self.client.post(f"/api/runs/{run_id}/exchange", json=body)

    async def at_rest(self, run: dict[str, Any]) -> dict[str, Any]:
        """The run standing at the resting place the road holds before its threshold 3, with
        nothing taken, as read back."""
        state = self.store.load(run["id"])
        place = state.road[3].rest
        assert place is not None
        self.store.save(state.model_copy(update={"rest": RestStop(place=place)}))
        at_rest = (await self.client.get(f"/api/runs/{run['id']}")).json()
        assert at_rest["rest"] is not None, "the view does not show the resting place"
        return at_rest

    async def past(self, run_id: str, index: int | str) -> httpx.Response:
        return await self.client.get(f"/api/runs/{run_id}/history/{index}")

    async def end(self, run_id: str) -> httpx.Response:
        return await self.client.post(f"/api/runs/{run_id}/end")


@asynccontextmanager
async def serving(runs: Path, *contents: Content, seed: int = SEED) -> AsyncIterator[Api]:
    """The run routes on an app of their own that holds the worlds of `contents`, over the runs in
    the folder `runs` and the rehearsal arbiter with no pause, every run on `seed`."""
    worlds, store, alerts = worlds_of(*contents), FileRunStore(runs), RecordedAlerts()
    tellings = Tellings(
        store, worlds, partial(rehearsal, pause_s=0), retry_pauses=(), alerts=alerts
    )
    app = create_app(
        load_settings({"ARBITER": "rehearsal", "RUN_SPEND_CAP_USD": str(CAP)}),
        parts=AppParts(worlds, store, tellings, seed=lambda: seed, alerts=alerts),
        configure_logging=False,
    )
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            yield Api(client, app, store, tellings, alerts)
    finally:
        await tellings.close()


def hold_tellings(monkeypatch: pytest.MonkeyPatch) -> asyncio.Event:
    """Holds every telling before its first call until the returned event is set."""
    gate = asyncio.Event()
    real_tell = tellings_module.tell

    async def held_tell(*args: Any, **kwargs: Any) -> Any:
        await gate.wait()
        return await real_tell(*args, **kwargs)

    monkeypatch.setattr(tellings_module, "tell", held_tell)
    return gate


def events(response: httpx.Response) -> list[tuple[int, str, dict[str, Any]]]:
    """The server-sent events in a response body: id, name and payload."""
    parsed = []
    for block in response.text.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.split("\n"))
        parsed.append((int(fields["id"]), fields["event"], json.loads(fields["data"])))
    return parsed


def walkers(run: dict[str, Any]) -> list[str]:
    return [member["member"] for member in run["crew"] if member["status"] != "lost"]


def recons(run: dict[str, Any]) -> list[dict[str, Any]]:
    """The recon actions of the resting place the run stands at, the farthest-reaching first."""
    found = [a for a in run["rest"]["actions"] if a["effect"]["kind"] == "recon"]
    return sorted(found, key=lambda action: -action["effect"]["ahead"])


def carrier(run: dict[str, Any]) -> dict[str, Any] | None:
    """The first walking member, in crew order, who carries an item."""
    return next((m for m in run["crew"] if m["status"] != "lost" and m["item"]), None)


def paying(action: dict[str, Any], run: dict[str, Any]) -> dict[str, Any]:
    """The body that takes `action`, paid when it costs an item with what the first walker who
    carries one holds, naming them as the payer (a run starts with no spares: ADR-0037)."""
    if not action["cost"]:
        return {"action": action["id"]}
    payer = carrier(run)
    assert payer is not None, "nobody walking carries an item to pay with"
    return {"action": action["id"], "paid": payer["item"], "payer": payer["member"]}
