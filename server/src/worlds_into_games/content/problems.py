"""One thing wrong with a setting, and where it is: the file, and the place inside it."""

from dataclasses import dataclass

__all__ = ["Problem", "extend_path", "where"]


def extend_path(path: str, *parts: str | int) -> str:
    """A path inside a file extended by field names and list indexes: `asks.variants[0].id`."""
    for part in parts:
        if isinstance(part, int):
            path += f"[{part}]"
        elif path:
            path += f".{part}"
        else:
            path = part
    return path


def where(file: str, path: str) -> str:
    """The file, and the place inside it unless that is the whole file."""
    return f"{file} {path}" if path else file


@dataclass(frozen=True)
class Problem:
    """One thing wrong with a setting: the file (relative to the setting folder), the path inside
    it ('' for the whole file; a heading in a text file), and what is wrong."""

    file: str
    path: str
    message: str

    def __str__(self) -> str:
        return f"{where(self.file, self.path)}: {self.message}"
