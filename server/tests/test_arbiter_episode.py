"""The bound episode schema: what both providers are sent stays inside their structured-output
limits, grades read in any casing, and `first_beat_offset` finds where the first narrated beat
ends in the streamed JSON."""

import json
from collections.abc import Callable, Iterator
from typing import Any

import anthropic
import pytest
from openai.lib._pydantic import to_strict_json_schema  # what the OpenAI SDK sends for a model

from narrative_rogue.arbiter.episode import Episode, Grade, PieceEffect, first_beat_offset
from tests.arbiter_support import beat, episode_data, judged, wound

# --- first_beat_offset ---------------------------------------------------------------------------

TRICKY = 'He said "turns": [{"beats": [{}]}] and walked off }}] {'
TURNS_FIRST = ("turns", "judgement", "aftermath")


def tricky_episode_data() -> dict[str, Any]:
    """An episode whose judgement comes first and is full of decoys: nested objects inside
    `judgement.turns`, and strings holding braces, brackets, quotes and the key names."""
    data = episode_data(
        [
            judged("setback", wound("idris"), wound("tariq"), cause=("idris", "spent")),
            judged("mixed"),
            judged("success"),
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


@pytest.mark.parametrize(
    "dump",
    [
        pytest.param(lambda data: json.dumps(data), id="compact"),
        pytest.param(lambda data: json.dumps(data, indent=2), id="indented"),
        pytest.param(
            lambda data: json.dumps({key: data[key] for key in TURNS_FIRST}), id="turns-first"
        ),
        pytest.param(lambda data: json.dumps(data, ensure_ascii=True, indent="\t"), id="tabs"),
    ],
)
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


# --- reading what a model sends -------------------------------------------------------------------


def test_grades_and_effects_parse_in_any_casing() -> None:
    data = episode_data([judged("Setback"), judged("MIXED"), judged("success")], grade="Triumph")
    data["judgement"]["pieces"][0]["effect"] = "DECISIVE"
    episode = Episode.model_validate_json(json.dumps(data))
    assert [turn.outcome for turn in episode.judgement.turns] == [
        Grade.setback,
        Grade.mixed,
        Grade.success,
    ]
    assert episode.judgement.grade is Grade.triumph
    assert episode.judgement.pieces[0].effect is PieceEffect.decisive


def test_an_unknown_grade_is_still_refused() -> None:
    data = episode_data(grade="glorious")
    with pytest.raises(ValueError, match="grade"):
        Episode.model_validate(data)


def test_grades_order_from_worst_to_best_one_level_apart() -> None:
    worst_to_best = sorted(Grade, key=lambda grade: grade.ordinal)
    assert worst_to_best[0] is Grade.catastrophe
    assert worst_to_best[-1] is Grade.triumph
    assert [grade.ordinal for grade in worst_to_best] == list(range(len(Grade)))
    assert Grade.mixed.ordinal - Grade.setback.ordinal == 1


# --- the schema each provider is sent -------------------------------------------------------------

SIZE_CONSTRAINTS = {
    "minItems",
    "maxItems",
    "minLength",
    "maxLength",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
}
MAX_ANY_OF = 16  # Anthropic: union-typed parameters per request
MAX_NESTING = 10  # OpenAI: object nesting levels

Schema = dict[str, Any]

PROVIDER_SCHEMAS: dict[str, Callable[[], Schema]] = {
    # The source both providers' schemas are made from.
    "pydantic": Episode.model_json_schema,
    # What langchain-anthropic sends as output_config.format (it calls transform_schema).
    "anthropic": lambda: anthropic.transform_schema(Episode),
    # What the OpenAI SDK sends for a Pydantic response_format in strict mode. It marks every
    # property required by itself, so the required check bites on the other two.
    "openai": lambda: to_strict_json_schema(Episode),
}


def schema_nodes(node: Schema) -> Iterator[Schema]:
    """Every subschema of `node`, itself included: never a `properties` mapping itself."""
    yield node
    for definition in node.get("$defs", {}).values():
        yield from schema_nodes(definition)
    for prop in node.get("properties", {}).values():
        yield from schema_nodes(prop)
    if isinstance(node.get("items"), dict):
        yield from schema_nodes(node["items"])
    for key in ("anyOf", "oneOf", "allOf", "prefixItems"):
        for inner in node.get(key, []):
            yield from schema_nodes(inner)


def object_depth(node: Schema, root: Schema, refs: tuple[str, ...] = ()) -> int:
    """How many objects deep `node` nests, following $refs; a $ref inside itself is recursion."""
    if "$ref" in node:
        ref = node["$ref"]
        assert ref not in refs, f"the schema recurses through {ref}"
        target: Any = root
        for part in ref.removeprefix("#/").split("/"):
            target = target[part]
        return object_depth(target, root, (*refs, ref))
    inner: list[Schema] = list(node.get("properties", {}).values())
    if isinstance(node.get("items"), dict):
        inner.append(node["items"])
    for key in ("anyOf", "oneOf", "allOf"):
        inner += node.get(key, [])
    own = 1 if node.get("type") == "object" else 0
    return own + max((object_depth(child, root, refs) for child in inner), default=0)


@pytest.mark.parametrize("provider", list(PROVIDER_SCHEMAS))
def test_the_bound_schema_stays_inside_both_providers_limits(provider: str) -> None:
    schema = PROVIDER_SCHEMAS[provider]()
    nodes = list(schema_nodes(schema))
    objects = [node for node in nodes if node.get("type") == "object"]
    assert len(objects) >= 10

    for node in objects:
        properties = node.get("properties")
        assert properties, f"an object without properties (a dict field?): {node.get('title')}"
        assert set(node.get("required", [])) == set(properties), node.get("title")
        assert node.get("additionalProperties") is False, node.get("title")
    for node in nodes:
        assert "default" not in node, node
        assert not SIZE_CONSTRAINTS & set(node), node
    # Both counts see something, so neither check can pass by counting nothing.
    assert 0 < sum("anyOf" in node for node in nodes) <= MAX_ANY_OF
    assert 2 < object_depth(schema, schema) < MAX_NESTING
