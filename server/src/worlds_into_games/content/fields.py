"""The kinds of text and the strictness the models of a setting's files share."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

__all__ = ["Line", "Strict", "Text"]

# Any line or paragraph; surrounding whitespace (a YAML block's trailing newline) is dropped, and it
# may not be empty.
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
# The same on one line, as for the middle of a sentence.
Line = Annotated[Text, StringConstraints(pattern=r"^[^\r\n]*$")]


class Strict(BaseModel):
    """A part of a file that refuses a key it does not know."""

    model_config = ConfigDict(extra="forbid", frozen=True)
