"""What the player may never see, end to end through the run's routes (ADR-0021, ADR-0031,
ADR-0036): no view or event shows what the road ahead hides beyond what recon revealed, and a
crossed threshold keeps its rolled parts, hook and deciding lines on the server."""

from collections.abc import Iterator
from typing import Any

from tests.api_support import CONTENT, Api, carrier, events, paying, recons, walkers
from worlds_into_games.content.models import SLOT_NAMES
from worlds_into_games.run.state import RunState


def _texts(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, inner in value.items():
            yield key
            yield from _texts(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from _texts(inner)


def _secrets_of(challenge_ids: list[str], held_wounds: set[str]) -> set[str]:
    """What must stay hidden while these challenges are not crossed: every variant's id, facts
    and why, every clue's id and wording, every consequence's `when`, every hook, every rumour's
    pointer; and every wound card nobody holds. What the crew know (`_known`) is taken out by the
    caller."""
    hidden: set[str] = set()
    for challenge_id in challenge_ids:
        challenge = CONTENT.challenges[challenge_id]
        for entry in challenge.consequences:
            hidden.add(entry.when)
        for slot in SLOT_NAMES:
            for variant in getattr(challenge, slot).variants:
                hidden |= {variant.id, variant.facts, variant.why}
                hidden |= {clue.id for clue in variant.clues}
                hidden |= {clue.wording for clue in variant.clues}
                hidden |= {entry.when for entry in variant.consequences}
        hidden |= {hook.id for hook in challenge.hooks} | {hook.line for hook in challenge.hooks}
    for card in CONTENT.wound_cards.values():
        if card.id not in held_wounds:
            hidden |= {card.id, card.cost}
    return hidden


def _known(state: RunState) -> set[str]:
    """What the crew know of the thresholds not yet crossed: the facts of each part recon turned
    face-up and the wording of each clue it heard."""
    facts = {
        CONTENT.variants[state.road[face.threshold].rolled.of(face.part)].facts
        for face in state.face_up
        if face.threshold >= state.position
    }
    return facts | {
        CONTENT.clues[known.clue].wording
        for known in state.clues
        if known.threshold >= state.position
    }


def _beyond_reach(state: RunState) -> set[str]:
    """What must stay hidden of the road past the threshold ahead: every later threshold's
    opening, signs, stakes and passage for the wait (only its challenge's id, name and picture go
    out, once recon reached it), the challenge's id, name and picture of each one recon did not
    reach, and everything of each resting place the crew have not reached."""
    reached = {face.threshold for face in state.face_up} | {c.threshold for c in state.clues}
    hidden: set[str] = set()
    for index in range(state.position + 1, len(state.road)):
        challenge = CONTENT.challenges[state.road[index].challenge]
        hidden |= {challenge.opening, challenge.stakes, challenge.wait_passage, *challenge.signs}
        if index not in reached:
            hidden |= {challenge.id, challenge.name, challenge.picture.id}
    visited = {record.rest.place for record in state.history if record.rest is not None}
    if state.rest is not None:
        visited.add(state.rest.place)
    for place in CONTENT.resting_places.values():
        if place.id not in visited:
            hidden |= {place.name, place.description, place.picture.id}
            hidden |= {text for action in place.actions for text in (action.id, action.name)}
    return hidden


def _hidden(state: RunState, run: dict[str, Any]) -> set[str]:
    """Everything the player may not see as the run stands: what each threshold not yet crossed
    hides, less what recon revealed of it, and what lies beyond recon's reach."""
    road = [threshold.challenge for threshold in state.road[state.position :]]
    return (_secrets_of(road, _held_wounds(run)) - _known(state)) | _beyond_reach(state)


def _kept_once_told(state: RunState, crossing: int) -> set[str]:
    """What the crossing at `crossing` in the history keeps on the server once told (ADR-0021):
    each rolled variant's `why` and its facts, less a part recon turned face-up, which the crew
    knew before they crossed; the hook its encounter drew; and the arbiter's deciding lines."""
    record = state.history[crossing]
    rolled = state.road[record.index].rolled
    known = {face.part for face in state.face_up_at(record.index)}
    kept: set[str] = set(record.episode.judgement.deciding)
    for slot in SLOT_NAMES:
        variant = CONTENT.variants[rolled.of(slot)]
        kept |= {variant.why} if slot in known else {variant.why, variant.facts}
    if record.hook is not None:
        kept.add(CONTENT.hooks[record.hook].line)
    return kept


def _held_wounds(run: dict[str, Any]) -> set[str]:
    """The wound cards the crew hold, a tended one (whose scar a member carries) included."""
    scars = {scar["id"] for member in run["crew"] for scar in member["scars"]}
    held = {wound["id"] for member in run["crew"] for wound in member["wounds"]}
    return held | {card.id for card in CONTENT.wound_cards.values() if card.scar.id in scars}


def _leaks(documents: list[object], hidden: set[str]) -> list[str]:
    texts = [text for document in documents for text in _texts(document)]
    return sorted(secret for secret in hidden if any(secret in text for text in texts))


async def _take_every_recon(api: Api, run: dict[str, Any]) -> list[dict[str, Any]]:
    """Every run view answered while the run takes each recon its resting place offers, the
    farthest-reaching first, as many as the visit allows, a priced one paid with a walker's
    carried item (`paying`). A recon that costs an item when nobody walking carries one, or with
    nothing left to reveal, is skipped."""
    answered: list[dict[str, Any]] = []
    for recon in recons(run)[: run["rest"]["actions_left"]]:
        if recon["cost"] and carrier(run) is None:
            continue
        response = await api.act(run["id"], paying(recon, run))
        if response.status_code == 422:
            continue
        assert response.status_code == 200, response.text
        run = response.json()
        answered.append(run)
    return answered


async def test_no_view_or_event_shows_what_the_road_ahead_hides(api: Api):
    """Plays the shipped content to the resting place before threshold 3, the lookout, takes
    every recon it offers, and crosses that threshold. Before each Set out and after each
    telling, no view or event holds what a threshold not yet crossed hides beyond what recon
    revealed, nothing of a later threshold recon did not reach, and nothing of a resting place
    not reached."""
    catalogue = (await api.client.get("/api/content")).json()
    run = await api.start()
    while run["end"] is None and run["position"] <= 3:
        before: list[object] = [catalogue, run]
        assert (run["rest"] is not None) == (run["position"] == 3), run["position"]
        if run["rest"] is not None:
            before += await _take_every_recon(api, run)
            run = before[-1]
            assert isinstance(run, dict)
            later = run["ahead"]
            assert any(entry["face_up"] for entry in later), "no later part was turned face-up"
            assert any(entry["clues"] for entry in later), "no clue of a later threshold was heard"
        state = api.store.load(run["id"])
        before.append((await api.set_out(run, *walkers(run)[:3])).json())
        assert _leaks(before, _hidden(state, run)) == [], f"before threshold {state.position}"

        told = events(await api.follow(run["id"]))
        assert told[-1][1] == "told"
        run = told[-1][2]["run"]
        past = (await api.past(run["id"], run["position"] - 1)).json()
        after = [*(payload for _, _, payload in told), past]
        state = api.store.load(run["id"])
        assert _leaks(after, _hidden(state, run)) == [], f"after threshold {state.position - 1}"
        # Nor what the threshold just crossed keeps on the server once told.
        assert _leaks(after, _kept_once_told(state, -1)) == [], f"told {state.position - 1}"

    assert run["position"] == 4, "the road did not reach past its first resting place"
    visit = run["history"][3]["rest"]
    assert visit is not None, "the History does not keep the visit"
    taken = [line for line in visit["taken"] if line["kind"] == "recon"]
    # The History's recon lines carry a part and a clue of a threshold past the one crossed, still
    # ahead when the check after it read them.
    for finds in ("face_up", "clues"):
        indices = [find["index"] for line in taken for find in line[finds]]
        assert any(index >= run["position"] for index in indices), finds


async def test_a_crossed_threshold_keeps_its_parts_hook_and_deciding_lines_on_the_server(api: Api):
    """Neither the `told` event nor the crossing read again carries a reveal: the threshold's
    rolled parts' facts and why, the hook its encounter drew and the arbiter's deciding lines stay
    on the server, as the owner decided on 2026-11-29 (ADR-0021)."""
    run = await api.start()
    assert (await api.set_out(run, *walkers(run)[:3])).status_code == 202
    told = events(await api.follow(run["id"]))
    assert told[-1][1] == "told"
    past = (await api.past(run["id"], 0)).json()
    state = api.store.load(run["id"])
    record = state.history[0]
    rolled = [CONTENT.variants[state.road[0].rolled.of(slot)] for slot in SLOT_NAMES]
    # The crossing holds every kind of secret the check looks for, none of it known beforehand,
    # so the check cannot pass for want of one.
    assert all(variant.facts and variant.why for variant in rolled)
    assert state.face_up_at(0) == ()
    assert record.hook is not None and record.episode.judgement.deciding

    assert "reveal" not in told[-1][2] and "reveal" not in past["told"]
    sent = [*(payload for _, _, payload in told), past]
    assert _leaks(sent, _kept_once_told(state, 0)) == []
