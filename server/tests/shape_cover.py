"""Which cases of a response model a set of answers shows: every nullable field with and without a
value, every value of an enumerated one, every kind of a union, and every list with something in
it. Samples that leave a case out would say nothing about it."""

from collections.abc import Iterator
from functools import cache
from typing import Any

from pydantic import BaseModel, TypeAdapter

# In place of a value: every case there is.
_ANY = object()


@cache
def _schema(model: type[BaseModel]) -> dict[str, Any]:
    return TypeAdapter(model).json_schema(mode="serialization")


def cases_of(model: type[BaseModel]) -> set[str]:
    """Every case answers of `model` can show, such as `MemberView.lost_at: null`."""
    return _cases(model, _ANY)


def cases_in(model: type[BaseModel], answer: Any) -> set[str]:
    """The cases `answer`, an answer of `model` as sent, shows."""
    return _cases(model, answer)


def _cases(model: type[BaseModel], value: Any) -> set[str]:
    schema = _schema(model)
    return set(_walk(schema, schema.get("$defs", {}), model.__name__, value))


def _walk(schema: dict[str, Any], defs: dict[str, Any], at: str, value: Any) -> Iterator[str]:
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[1]
        yield from _walk(defs[name], defs, name, value)
    elif "oneOf" in schema:
        by_kind = schema["discriminator"]["mapping"]
        field = schema["discriminator"]["propertyName"]
        for kind, ref in by_kind.items():
            if value is _ANY or value[field] == kind:
                yield from _walk({"$ref": ref}, defs, at, value)
    elif "anyOf" in schema:
        if value is _ANY or value is None:
            yield f"{at}: null"
        if value is not None:
            yield f"{at}: set"
            for option in schema["anyOf"]:
                if option.get("type") != "null":
                    yield from _walk(option, defs, at, value)
    elif "enum" in schema or "const" in schema:
        for each in schema.get("enum", [schema.get("const")]):
            if value is _ANY or value == each:
                yield f"{at}: {each}"
    elif schema.get("type") == "array":
        if value is _ANY or value:
            yield f"{at}: not empty"
        for item in [_ANY] if value is _ANY else value:
            yield from _walk(schema["items"], defs, at, item)
    else:
        for name, field in schema.get("properties", {}).items():
            inside = _ANY if value is _ANY else value[name]
            yield from _walk(field, defs, f"{at}.{name}", inside)
