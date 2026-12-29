"""One file's bytes as text, as YAML, and as a model: what cannot be read is added to the problems
found so far, and None comes back."""

import yaml
from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails

from worlds_into_games.content.fields import PATTERNS
from worlds_into_games.content.problems import Problem, extend_path

__all__ = ["document_in", "text_in", "validated"]

_NOT_UTF_8 = "not readable as UTF-8 text; save it with the encoding UTF-8"


def text_in(name: str, data: bytes, problems: list[Problem]) -> str | None:
    """The file's text without its outer blank lines, each line end as LF, whatever editor wrote
    the file; an empty file is a problem."""
    try:
        text = data.decode("utf-8-sig").replace("\r\n", "\n").strip()
    except UnicodeDecodeError:
        problems.append(Problem(name, "", _NOT_UTF_8))
        return None
    if not text:
        problems.append(Problem(name, "", "is empty"))
        return None
    return text


def document_in(
    name: str, data: bytes, problems: list[Problem], *, when_empty: object | None = None
) -> object | None:
    """The file's YAML document; `when_empty` for a file that holds nothing but comments, which is a
    problem where None is given."""
    try:
        document: object = yaml.safe_load(data.decode("utf-8"))
    except UnicodeDecodeError:
        problems.append(Problem(name, "", _NOT_UTF_8))
        return None
    except yaml.YAMLError as error:
        problems.append(Problem(name, "", _unread(error)))
        return None
    except ValueError as error:
        # YAML takes 2031-13-01 for a date, and fails to make one of it.
        said = f"holds a date that does not exist ({error}); put quotes around it"
        problems.append(Problem(name, "", said))
        return None
    if document is None:
        document = when_empty
    if document is None:
        problems.append(Problem(name, "", "is empty"))
    return document


def _unread(error: yaml.YAMLError) -> str:
    """What keeps a file from being YAML, in one line, and the mistake its writer likely made."""
    if not isinstance(error, yaml.MarkedYAMLError) or error.problem_mark is None:
        return f"not readable as YAML: {error}"
    problem = error.problem or ""
    if problem == "mapping values are not allowed here":
        likely = 'a text with a colon in it needs quotes around it, as in "The door: shut"'
    elif "\\t" in problem:
        likely = "indent with spaces, not with tabs"
    elif "cannot start any token" in problem or "alias" in problem:
        likely = "a text that starts with a sign such as @ or * needs quotes around it"
    else:
        likely = (
            "look there and just above for a quote left open, a text of which only a part is in "
            "quotes, or a line indented wrongly"
        )
    return f"not readable as YAML at line {error.problem_mark.line + 1} ({problem}): {likely}"


def _said(detail: ErrorDetails) -> str:
    """What is wrong with a value, in an author's words where Pydantic's are a programmer's."""
    about = detail.get("ctx", {})
    match detail["type"]:
        case "missing":
            return "is missing"
        case "extra_forbidden":
            return "is no key that belongs here"
        case "value_error":
            return detail["msg"].removeprefix("Value error, ")
        case "string_too_short":
            return "is empty"
        case _ if detail["input"] is None:
            return "is empty"
        case "string_type":
            return "must be a text; put quotes around it"
        case "string_pattern_mismatch":
            return PATTERNS.get(about.get("pattern", ""), detail["msg"])
        case "literal_error":
            return f"must be {about['expected']}, not {detail['input']!r}"
        case "union_tag_invalid":
            key = about["discriminator"]
            return f"{key} must be one of {about['expected_tags']}, not {about['tag']!r}"
        case "union_tag_not_found":
            return f"has no {about['discriminator']}"
        case "tuple_type" | "frozen_set_type":
            return 'must be a list, each entry starting with "- "'
        case "model_type" | "dict_type":
            return "must be a group of keys, each on a line of its own, indented under this one"
        case _:
            return detail["msg"].replace("Input should be", "must be")


def validated[M: BaseModel](
    model: type[M], data: object, file: str, path: str, problems: list[Problem]
) -> M | None:
    """`data` as a `model`, or None after adding one problem per validation error."""
    try:
        return model.model_validate(data)
    except ValidationError as error:
        problems.extend(
            Problem(file, extend_path(path, *detail["loc"]), _said(detail))
            for detail in error.errors()
        )
        return None
