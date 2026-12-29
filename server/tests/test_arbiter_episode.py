"""The bound episode schema: what the provider is sent stays inside its structured-output limits,
and inside the tighter union limit another provider sets, and enum values read in any casing.
Reading the schema's JSON as it streams is tested in `test_arbiter_episode_stream.py`."""

import json
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from openai.lib._pydantic import to_strict_json_schema  # what the OpenAI SDK sends for a model

from tests.arbiter_support import episode_data, judged
from worlds_into_games.arbiter.episode import Ask, Episode, PieceEffect

# --- reading what a model sends -------------------------------------------------------------------


def test_asks_and_effects_parse_in_any_casing() -> None:
    data = episode_data([judged(ask="UNMET"), judged(ask="Met"), judged(ask="met")])
    data["judgement"]["pieces"][0]["effect"] = "DECISIVE"
    episode = Episode.model_validate_json(json.dumps(data))
    assert [turn.ask for turn in episode.judgement.turns] == [Ask.unmet, Ask.met, Ask.met]
    assert episode.judgement.pieces[0].effect is PieceEffect.decisive


# A demand is met or not (concept/decisions.md): an ask done only in part is unmet.
@pytest.mark.parametrize("ask", ["partly", "Partly", "mostly"])
def test_an_ask_other_than_met_or_unmet_is_refused(ask: str) -> None:
    data = episode_data([judged(), judged(ask=ask), judged()])
    with pytest.raises(ValueError, match="ask"):
        Episode.model_validate(data)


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
# Anthropic's limit on union-typed parameters per request, kept so that another provider stays
# possible at no cost (the arbiter runs on OpenAI alone, ADR-0012).
MAX_ANY_OF = 16
MAX_NESTING = 10  # OpenAI: object nesting levels

Schema = dict[str, Any]

PROVIDER_SCHEMAS: dict[str, Callable[[], Schema]] = {
    # The source the provider's schema is made from.
    "pydantic": Episode.model_json_schema,
    # What the OpenAI SDK sends for a Pydantic response_format in strict mode. It marks every
    # property required by itself, so the required check bites on the source.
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
def test_the_bound_schema_stays_inside_the_providers_limits(provider: str) -> None:
    schema = PROVIDER_SCHEMAS[provider]()
    nodes = list(schema_nodes(schema))
    objects = [node for node in nodes if node.get("type") == "object"]
    assert len(objects) >= 9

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
