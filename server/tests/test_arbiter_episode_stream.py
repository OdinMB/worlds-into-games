"""Reading an episode's JSON as it streams: `EpisodeReader` reports each part the moment its JSON
closes, the same parts whatever the chunking, and `first_beat_offset` finds where the first
narrated beat ends."""

import json
import random
from collections.abc import Callable
from typing import Any

import pytest

from tests.arbiter_support import beat, episode_data, judged, liability
from worlds_into_games.arbiter.episode import Beat, Episode, Judgement
from worlds_into_games.arbiter.episode_stream import (
    BeatText,
    EpisodeReader,
    JudgementText,
    RawPart,
    TurnClosed,
    TurnTitle,
    first_beat_offset,
)

# --- first_beat_offset ---------------------------------------------------------------------------

TRICKY = 'He said "turns": [{"beats": [{}]}] and walked off }}] {'
TURNS_FIRST = ("turns", "judgement", "aftermath")


def tricky_episode_data() -> dict[str, Any]:
    """An episode whose judgement comes first and is full of decoys: nested objects inside
    `judgement.turns`, and strings holding braces, brackets, quotes and the key names."""
    data = episode_data(
        [
            judged(
                "singing-dune-whistler-taken",
                "idris",
                fired=[liability("idris", "idris-work-song")],
                acted=["idris", "blue-bead"],
            ),
            judged("singing-dune-day-lost", "tariq"),
            judged(),
        ]
    )
    data["judgement"]["turns"][0]["summary"] = TRICKY
    data["judgement"]["deciding"] = [TRICKY, "\\", '"beats": [{']
    data["turns"][0]["title"] = TRICKY
    data["turns"][0]["beats"] = [
        beat(line="FIRST-BEAT {not a close}"),
        beat(line="SECOND-BEAT"),
    ]
    return data


def offset_by_decoding(text: str) -> int:
    """The oracle: decode the first beat object from its opening brace with the json module,
    and return where its decoding ended."""
    marker = text.index("FIRST-BEAT")
    start = text.rindex("{", 0, marker)
    _, end = json.JSONDecoder().raw_decode(text, start)
    return end


DUMPS = [
    pytest.param(lambda data: json.dumps(data), id="compact"),
    pytest.param(lambda data: json.dumps(data, indent=2), id="indented"),
    pytest.param(
        lambda data: json.dumps({key: data[key] for key in TURNS_FIRST}), id="turns-first"
    ),
    pytest.param(lambda data: json.dumps(data, ensure_ascii=True, indent="\t"), id="tabs"),
]


@pytest.mark.parametrize("dump", DUMPS)
def test_first_beat_offset_ends_at_the_top_level_first_beat(
    dump: Callable[[dict[str, Any]], str],
) -> None:
    text = dump(tricky_episode_data())
    offset = first_beat_offset(text)
    assert offset is not None
    assert offset == offset_by_decoding(text)
    assert text[offset - 1] == "}"
    assert "SECOND-BEAT" not in text[:offset]


def test_first_beat_offset_matches_the_schema_dump() -> None:
    episode = Episode.model_validate(tricky_episode_data())
    text = episode.model_dump_json()
    first_beat = episode.turns[0].beats[0].model_dump_json()
    assert first_beat_offset(text) == text.index(first_beat) + len(first_beat)


def test_first_beat_offset_reads_escaped_key_names() -> None:
    escaped = '"tur\\u006es": [{"title"'
    text = json.dumps(tricky_episode_data()).replace('"turns": [{"title"', escaped)
    assert escaped in text
    assert first_beat_offset(text) == offset_by_decoding(text)


def test_first_beat_offset_is_none_until_the_first_beat_closes() -> None:
    text = json.dumps(tricky_episode_data())
    end = offset_by_decoding(text)
    assert first_beat_offset(text[: end - 1]) is None
    assert first_beat_offset(text[:end]) == end
    assert first_beat_offset(text[: text.index("FIRST-BEAT")]) is None


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("", id="empty"),
        pytest.param("not json", id="not-json"),
        pytest.param('[{"turns": [{"beats": [{}]}]}]', id="root-is-a-list"),
        pytest.param('{"judgement": {"turns": [{"beats": [{}]}]}}', id="beat-only-in-judgement"),
        pytest.param('{"turns": [{"beats": []}, {"beats": [{}]}]}', id="first-turn-empty"),
        pytest.param('{"turns": [{"beats": [{"line": "unterminated}', id="open-string"),
    ],
)
def test_first_beat_offset_is_none_without_a_first_beat(text: str) -> None:
    assert first_beat_offset(text) is None


# --- EpisodeReader --------------------------------------------------------------------------------


def read(text: str, cuts: list[int] | None = None) -> list[RawPart]:
    """Every part a reader reports for `text` fed in pieces cut at `cuts` (whole by default)."""
    reader = EpisodeReader()
    bounds = [0, *sorted(cuts or []), len(text)]
    parts: list[RawPart] = []
    for start, end in zip(bounds, bounds[1:], strict=False):
        parts.extend(reader.feed(text[start:end]))
    return parts


def kinds(parts: list[RawPart]) -> list[tuple[Any, ...]]:
    """Each part's kind and place, without its text."""
    described: list[tuple[Any, ...]] = []
    for part in parts:
        match part:
            case JudgementText():
                described.append(("judgement",))
            case TurnTitle(turn=turn):
                described.append(("title", turn))
            case BeatText(turn=turn, position=position):
                described.append(("beat", turn, position))
            case TurnClosed(turn=turn):
                described.append(("closed", turn))
    return described


TRICKY_ORDER = [
    ("judgement",),
    ("title", 0),
    ("beat", 0, 0),
    ("beat", 0, 1),
    ("closed", 0),
    ("title", 1),
    ("beat", 1, 0),
    ("closed", 1),
    ("title", 2),
    ("beat", 2, 0),
    ("closed", 2),
]


@pytest.mark.parametrize("dump", DUMPS[:2] + DUMPS[3:])
def test_the_parts_are_reported_in_the_order_they_close(
    dump: Callable[[dict[str, Any]], str],
) -> None:
    assert kinds(read(dump(tricky_episode_data()))) == TRICKY_ORDER


def test_a_story_written_before_its_judgement_is_reported_in_that_order() -> None:
    data = tricky_episode_data()
    text = json.dumps({key: data[key] for key in TURNS_FIRST})
    assert kinds(read(text)) == [*TRICKY_ORDER[1:], ("judgement",)]


def test_each_part_carries_its_own_json_and_title() -> None:
    episode = Episode.model_validate(tricky_episode_data())
    text = json.dumps(tricky_episode_data(), indent=2)
    parts = read(text)
    judgement = next(part for part in parts if isinstance(part, JudgementText))
    assert Judgement.model_validate_json(judgement.json) == episode.judgement
    beats = [part for part in parts if isinstance(part, BeatText)]
    assert [Beat.model_validate_json(part.json) for part in beats] == [
        b for turn in episode.turns for b in turn.beats
    ]
    for part in beats:
        assert text[part.end - len(part.json) : part.end] == part.json
    titles = [part.title for part in parts if isinstance(part, TurnTitle)]
    assert titles == [turn.title for turn in episode.turns]


def test_the_same_parts_come_whatever_the_chunking() -> None:
    text = json.dumps(tricky_episode_data())
    whole = read(text)
    assert read(text, cuts=list(range(1, len(text)))) == whole
    rng = random.Random(7)
    for _ in range(25):
        cuts = rng.sample(range(1, len(text)), rng.randint(1, 60))
        assert read(text, cuts) == whole


def test_a_cut_just_after_an_escape_resumes_the_string() -> None:
    text = json.dumps(tricky_episode_data())
    escapes = [index + 1 for index, char in enumerate(text) if char == "\\"]
    assert escapes
    assert read(text, cuts=escapes) == read(text)


def test_nothing_is_reported_from_a_truncated_tail() -> None:
    text = json.dumps(tricky_episode_data())
    end = offset_by_decoding(text)
    assert kinds(read(text[: end - 1])) == [("judgement",), ("title", 0)]
    assert kinds(read(text[:end])) == [("judgement",), ("title", 0), ("beat", 0, 0)]


def test_a_title_that_is_not_a_string_is_not_reported() -> None:
    text = '{"turns": [{"title": null, "beats": [{}]}]}'
    assert kinds(read(text)) == [("beat", 0, 0), ("closed", 0)]


def test_escaped_key_names_are_read() -> None:
    text = json.dumps(tricky_episode_data()).replace('"title"', '"tit\\u006ce"')
    assert kinds(read(text)) == TRICKY_ORDER


@pytest.mark.parametrize(
    "text",
    [
        pytest.param('[{"turns": [{"title": "x", "beats": [{}]}]}]', id="root-is-a-list"),
        pytest.param('] {"turns": [{"title": "x", "beats": [{}]}]}', id="stray-close-first"),
    ],
)
def test_nothing_is_reported_without_a_root_object(text: str) -> None:
    assert read(text) == []
