"""One telling's events, replayable for any listener from any point, as server-sent events."""

import asyncio
import json

from worlds_into_games.api.feed import TellingFeed, sse


async def _all(feed: TellingFeed, after: int = 0) -> list[tuple[int, str]]:
    return [(event.id, event.name) async for event in feed.listen(after)]


async def test_a_listener_gets_every_event_in_order_then_the_live_ones_until_closed():
    feed = TellingFeed()
    feed.publish("step", {"turn": 1})
    listening = asyncio.create_task(_all(feed))
    await asyncio.sleep(0)
    feed.publish("beat", {"turn": 1})
    feed.close()
    assert await listening == [(1, "step"), (2, "beat")]


async def test_a_listener_resumes_after_the_last_event_it_saw():
    feed = TellingFeed()
    for name in ("step", "beat", "step-end"):
        feed.publish(name, {})
    feed.close()
    assert await _all(feed, after=2) == [(3, "step-end")]
    assert feed.closed and feed.last_id == 3


async def test_two_listeners_each_get_everything():
    feed = TellingFeed()
    first = asyncio.create_task(_all(feed))
    second = asyncio.create_task(_all(feed))
    await asyncio.sleep(0)
    feed.publish("step", {})
    await asyncio.sleep(0)
    feed.publish("beat", {})
    feed.close()
    assert await first == await second == [(1, "step"), (2, "beat")]


def test_an_event_is_written_as_its_id_name_and_one_line_of_json():
    feed = TellingFeed()
    event = feed.publish("beat", {"line": "Two\nlines"})
    text = sse(event)
    lines = text.split("\n")
    assert lines[:2] == ["id: 1", "event: beat"]
    assert json.loads(lines[2].removeprefix("data: ")) == {"line": "Two\nlines"}
    assert text.endswith("\n\n")
