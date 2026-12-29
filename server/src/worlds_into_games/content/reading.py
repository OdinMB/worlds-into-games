"""One file's bytes as text, as YAML, and as a model: what cannot be read is added to the problems
found so far, and None comes back."""

import yaml
from pydantic import BaseModel, ValidationError

from worlds_into_games.content.problems import Problem, extend_path

__all__ = ["document_in", "text_in", "validated"]


def text_in(name: str, data: bytes, problems: list[Problem]) -> str | None:
    """The file's text without its outer blank lines, each line end as LF, whatever editor wrote
    the file; an empty file is a problem."""
    try:
        text = data.decode("utf-8-sig").replace("\r\n", "\n").strip()
    except UnicodeDecodeError as error:
        problems.append(Problem(name, "", f"not readable as UTF-8 text: {error}"))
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
    except (UnicodeDecodeError, yaml.YAMLError) as error:
        problems.append(Problem(name, "", f"not readable as UTF-8 YAML: {error}"))
        return None
    if document is None:
        document = when_empty
    if document is None:
        problems.append(Problem(name, "", "is empty"))
    return document


def validated[M: BaseModel](
    model: type[M], data: object, file: str, path: str, problems: list[Problem]
) -> M | None:
    """`data` as a `model`, or None after adding one problem per validation error."""
    try:
        return model.model_validate(data)
    except ValidationError as error:
        problems.extend(
            Problem(file, extend_path(path, *detail["loc"]), detail["msg"])
            for detail in error.errors()
        )
        return None
