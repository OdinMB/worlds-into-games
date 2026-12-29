"""Reading an episode's JSON as it streams (ADR-0018).

The arbiter's reply is the bound `Episode` as JSON, written in the schema's order: the judgement,
then the narrated turns, then the aftermath (`arbiter.episode`). `EpisodeReader` is fed the
reply's visible text chunk by chunk, keeps its place between chunks (a string or an escape cut
by a chunk is resumed, never half-read), and reports each part the moment its JSON closes, in the
order it closes:

- `JudgementText`: the top-level `judgement` object;
- `TurnTitle`: a top-level turn's `title`, decoded, once its string closes;
- `BeatText`: one object of a top-level turn's `beats`;
- `TurnClosed`: a top-level turn's object.

Objects inside `judgement.turns`, and braces, brackets or key names inside strings, are skipped;
keys are compared decoded, so an escaped key name is read. Nothing is reported from an unclosed
tail, after the root object closes, or once the text stops being JSON (a close with nothing open,
or of the wrong kind). The reader checks no part against the schema: its consumers validate.

`first_beat_offset` is the same scanner over a whole text: where the first narrated beat ends,
for timing it.
"""

import json
from dataclasses import dataclass

__all__ = [
    "BeatText",
    "EpisodeReader",
    "JudgementText",
    "RawPart",
    "TurnClosed",
    "TurnTitle",
    "first_beat_offset",
]


@dataclass(frozen=True)
class JudgementText:
    """The top-level judgement object, as JSON text."""

    json: str


@dataclass(frozen=True)
class TurnTitle:
    """A narrated turn's title: the turn's index in `turns` (from 0) and the title decoded."""

    turn: int
    title: str


@dataclass(frozen=True)
class BeatText:
    """One narrated beat, as JSON text: its turn's index in `turns` and its own in that turn's
    `beats` (both from 0), and `end`, how many characters of all the text read run up to and
    including its closing brace."""

    turn: int
    position: int
    json: str
    end: int


@dataclass(frozen=True)
class TurnClosed:
    """A narrated turn's object closed: the turn's index in `turns` (from 0)."""

    turn: int


RawPart = JudgementText | TurnTitle | BeatText | TurnClosed


class _Container:
    """An open JSON object (with the key whose value is being read) or array (with the index of
    the element being read), and where it opened in the text."""

    def __init__(self, *, is_object: bool, start: int) -> None:
        self.is_object = is_object
        self.start = start
        self.key: str | None = None
        self.index = 0
        self.expects_key = is_object

    def next_entry(self) -> None:
        if self.is_object:
            self.expects_key = True
        else:
            self.index += 1


class EpisodeReader:
    """Reads one reply's text as it arrives; `feed` each chunk in order."""

    def __init__(self) -> None:
        self._text = ""
        self._at = 0
        self._stack: list[_Container] = []
        self._string_start: int | None = None
        self._escaped = False
        # The root object has closed, or the text stopped being JSON: nothing more is read.
        self._finished = False

    def feed(self, chunk: str) -> list[RawPart]:
        """The parts this chunk completes, in the order they closed."""
        if self._finished:
            return []
        self._text += chunk
        parts: list[RawPart] = []
        while self._at < len(self._text) and not self._finished:
            char = self._text[self._at]
            if self._string_start is not None:
                self._in_string(char, parts)
            else:
                self._outside_strings(char, parts)
            self._at += 1
        return parts

    def _in_string(self, char: str, parts: list[RawPart]) -> None:
        if self._escaped:
            self._escaped = False
        elif char == "\\":
            self._escaped = True
        elif char == '"' and self._string_start is not None:
            literal = self._text[self._string_start : self._at + 1]
            self._string_start = None
            self._string_closed(literal, parts)

    def _outside_strings(self, char: str, parts: list[RawPart]) -> None:
        if char == '"':
            self._string_start = self._at
        elif char in "{[":
            self._stack.append(_Container(is_object=char == "{", start=self._at))
        elif char in "}]":
            if not self._stack or self._stack[-1].is_object != (char == "}"):
                self._finished = True
                return
            closed = self._stack.pop()
            if closed.is_object:
                self._object_closed(closed, parts)
            if not self._stack:
                self._finished = True
        elif char == "," and self._stack:
            self._stack[-1].next_entry()

    def _string_closed(self, literal: str, parts: list[RawPart]) -> None:
        if not self._stack:
            return
        top = self._stack[-1]
        if top.expects_key:
            top.key = _decoded_key(literal)
            top.expects_key = False
            return
        turn = self._turn_index()
        if turn is not None and len(self._stack) == 3 and _is_object_at(self._stack[2], "title"):
            title = _decoded_string(literal)
            if title is not None:
                parts.append(TurnTitle(turn=turn, title=title))

    def _object_closed(self, closed: _Container, parts: list[RawPart]) -> None:
        stack, end = self._stack, self._at + 1
        if len(stack) == 1 and _is_object_at(stack[0], "judgement"):
            parts.append(JudgementText(json=self._text[closed.start : end]))
            return
        turn = self._turn_index()
        if turn is None:
            return
        if len(stack) == 2:
            parts.append(TurnClosed(turn=turn))
        elif len(stack) == 4 and _is_object_at(stack[2], "beats") and not stack[3].is_object:
            parts.append(
                BeatText(
                    turn=turn,
                    position=stack[3].index,
                    json=self._text[closed.start : end],
                    end=end,
                )
            )

    def _turn_index(self) -> int | None:
        """The index of the narrated turn being read, when inside the top-level `turns`."""
        stack = self._stack
        if len(stack) >= 2 and _is_object_at(stack[0], "turns") and not stack[1].is_object:
            return stack[1].index
        return None


def _is_object_at(container: _Container, key: str) -> bool:
    """Whether `container` is an object reading the value of `key`."""
    return container.is_object and container.key == key


def _decoded_key(literal: str) -> str:
    """A key's value (escapes resolved); the raw literal if it is malformed."""
    decoded = _decoded_string(literal)
    return literal if decoded is None else decoded


def _decoded_string(literal: str) -> str | None:
    """A JSON string literal's value, or None if it is malformed."""
    try:
        value: object = json.loads(literal)
    except ValueError:
        return None
    return value if isinstance(value, str) else None


def first_beat_offset(json_text: str) -> int | None:
    """Where the first narrated beat ends in an episode's JSON text, or None if it does not.

    The first narrated beat is the object at the top-level `turns[0].beats[0]`; the objects in
    `judgement.turns`, and braces or key names inside strings, are skipped. The text may be
    partial, as while streaming, and keys may come in any order.

    Returns the number of characters of `json_text` up to and including that object's closing
    brace (the brace's index + 1), always at least 1. It is counted in the same unit as the
    visible text a `StreamTimer` records, so `timer.time_at_offset(first_beat_offset(text))` is
    when the first beat was complete, provided `text` is the call's whole visible output.
    """
    for part in EpisodeReader().feed(json_text):
        if isinstance(part, BeatText) and part.turn == 0 and part.position == 0:
            return part.end
    return None
