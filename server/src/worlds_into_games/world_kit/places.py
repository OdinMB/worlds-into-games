"""Where in a YAML file something stands, as its author finds it: the line, and the path with each
entry of a list called by its id (`member-1.traits.member-1-trait-a.cost`)."""

import re
from collections.abc import Iterator
from dataclasses import dataclass

import yaml

__all__ = ["Place", "place_of", "texts"]


@dataclass(frozen=True)
class Place:
    """A line, counted from 1, and what stands there; an empty label for the whole file."""

    line: int
    label: str = ""

    def __str__(self) -> str:
        return f"line {self.line}, {self.label}" if self.label else f"line {self.line}"


def texts(document: str) -> Iterator[tuple[Place, str]]:
    """Every value in the YAML `document`, each with its place."""
    root = yaml.compose(document, Loader=yaml.SafeLoader)
    if root is not None:
        yield from _texts(root, Place(1))


def place_of(document: str, path: str) -> Place | None:
    """The place of a problem's `path` (`content.problems`) in `document`, or None where that cannot
    be read as YAML. What the path names and the file lacks, a missing key, keeps the line of what
    it is missing from."""
    try:
        node = yaml.compose(document, Loader=yaml.SafeLoader)
    except yaml.YAMLError:
        return None
    if node is None:
        return None
    place = Place(1)
    # `.[key]` is how Pydantic points at a key itself.
    steps: list[str] = re.findall(r"[^.\[\]]+", path.removesuffix(".[key]"))
    for index, step in enumerate(steps):
        inner = _inner(node, place.label)
        if step in inner:
            place, node = inner[step]
        elif all(value.value != step for _, value in inner.values()):
            return Place(place.line, _joined(place.label, ".".join(steps[index:])))
        # Else the step is a kind, as an effect's, which Pydantic names before the effect's fields.
    return place


def _texts(node: yaml.Node, place: Place) -> Iterator[tuple[Place, str]]:
    if isinstance(node, yaml.ScalarNode):
        yield place, str(node.value)
    for inner_place, inner in _inner(node, place.label).values():
        yield from _texts(inner, inner_place)


def _inner(node: yaml.Node, label: str) -> dict[str, tuple[Place, yaml.Node]]:
    """What stands directly in `node`, by its key, or by its number in a list."""
    if isinstance(node, yaml.MappingNode):
        return {
            str(key.value): (Place(key.start_mark.line + 1, _joined(label, str(key.value))), value)
            for key, value in node.value
        }
    if isinstance(node, yaml.SequenceNode):
        return {
            str(index): (Place(entry.start_mark.line + 1, _entry_label(entry, index, label)), entry)
            for index, entry in enumerate(node.value)
        }
    return {}


def _entry_label(entry: yaml.Node, index: int, label: str) -> str:
    if isinstance(entry, yaml.MappingNode):
        for key, value in entry.value:
            if key.value == "id" and isinstance(value, yaml.ScalarNode):
                return _joined(label, str(value.value))
    # Counted from 1, since it is read by a person.
    return f"{label} no. {index + 1}".strip()


def _joined(label: str, step: str) -> str:
    return f"{label}.{step}" if label else step
