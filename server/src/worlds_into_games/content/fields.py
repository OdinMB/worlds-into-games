"""The kinds of text and the strictness the models of a setting's files share."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

__all__ = [
    "KEBAB",
    "PATTERNS",
    "Address",
    "Host",
    "Id",
    "Line",
    "Many",
    "One",
    "Strict",
    "Text",
    "Word",
]

KEBAB = r"[a-z0-9]+(?:-[a-z0-9]+)*"

_ID = rf"^{KEBAB}$"
_LINE = r"^[^\r\n]*$"
_WORD = r"^[a-z]+$"
_ONE = r"^an? \p{L}+(?:[ -]\p{L}+)*$"
_MANY = r"^\p{L}+(?:[ -]\p{L}+)*$"
_HOST = r"^[a-z0-9-]+(\.[a-z0-9-]+)+$"
_ADDRESS = r"^https?://[^\s\"'<>]+$"

# A content id: kebab-case, and unique across every kind of content in a setting (ADR-0003). The
# arbiter cites pieces by these bare ids.
Id = Annotated[str, StringConstraints(pattern=_ID)]
# Any line or paragraph; surrounding whitespace (a YAML block's trailing newline) is dropped, and it
# may not be empty.
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
# The same on one line, as for the middle of a sentence.
Line = Annotated[Text, StringConstraints(pattern=_LINE)]
# One lower-case word without a hyphen.
Word = Annotated[str, StringConstraints(pattern=_WORD)]
# What a world calls one of a kind of thing, with its article, and several of them.
One = Annotated[str, StringConstraints(pattern=_ONE)]
Many = Annotated[str, StringConstraints(pattern=_MANY)]
# A host's bare name, as it stands between `https://` and the first slash.
Host = Annotated[str, StringConstraints(pattern=_HOST)]
Address = Annotated[str, StringConstraints(pattern=_ADDRESS)]

# What each pattern asks for, in words, for an author whose text does not fit it.
PATTERNS = {
    _ID: "must be lower-case letters and digits, with hyphens between words, as in 'old-bell'",
    _LINE: "must be on one line",
    _WORD: "must be one word in lower-case letters, without a hyphen",
    _ONE: "must be a or an and a word or two, as in 'a house rule'",
    _MANY: "must be a word or two without a or the, as in 'house rules'",
    _HOST: "must be the name alone, without https:// or a slash, as in 'my-world.example.org'",
    _ADDRESS: "must be a whole address, as in 'https://example.org/my-world'",
}


class Strict(BaseModel):
    """A part of a file that refuses a key it does not know."""

    model_config = ConfigDict(extra="forbid", frozen=True)
