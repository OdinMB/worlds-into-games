"""What a world still needs, for its author, the most urgent first. Only what stops the game is
wrong; the rest is what there is still to do, and a world is playable long before it is done."""

from collections import defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path

from worlds_into_games.content.library import Content
from worlds_into_games.content.setting import EXAMPLE_FILE
from worlds_into_games.world_kit.assets import Asset, assets
from worlds_into_games.world_kit.on_disk import Stray, files_in, missing, strays
from worlds_into_games.world_kit.open_world import open_world
from worlds_into_games.world_kit.unwritten import MARK, Unwritten, unwritten

__all__ = ["Report", "report"]

# A file with more unwritten texts than this is told as a number: a new world has over 500.
_NAMED = 10


@dataclass(frozen=True)
class Report:
    """What there is still to do in a world that can be played."""

    name: str
    unwritten: tuple[Unwritten, ...]
    has_example: bool
    missing: tuple[Asset, ...]
    strays: tuple[Stray, ...]
    wrong_picture_ids: tuple[str, ...]

    def __str__(self) -> str:
        parts = [part for part in self._parts() if part]
        if not parts:
            return f"{self.name} can be played, and nothing is missing."
        return "\n\n".join([f"{self.name} can be played. What is still to do:", *parts])

    def _parts(self) -> Iterator[str]:
        yield _still_to_write(self.unwritten)
        if not self.has_example:
            yield (
                f"There is no {EXAMPLE_FILE}: one encounter told well, which shows the AI how. The "
                f"game plays without it, but live stories get worse. For how one looks, see "
                f"worlds/salt_caravan/{EXAMPLE_FILE}."
            )
        pictures = [asset for asset in self.missing if asset.kind == "picture"]
        sounds = [asset for asset in self.missing if asset.kind == "sound"]
        yield _not_there("Pictures not there yet", pictures)
        yield _not_there("Sounds not there yet", sounds)
        if self.missing:
            yield (
                f"They go into worlds/{self.name}/ under these names; make a folder that isn't "
                "there. A .png does as well as a .webp.\n"
                f"A prompt for each: npm run world -- prompts {self.name}"
            )
        yield _listed(
            "Files that need a look",
            [f"{stray.file}: {stray.why}" for stray in self.strays],
        )
        yield _listed("Picture ids that name no piece of this world", self.wrong_picture_ids)


def report(worlds_dir: Path, name: str) -> Report:
    """What there is still to do in the world called `name`; `open_world`'s errors where it cannot
    be played."""
    content = open_world(worlds_dir, name)
    folder = worlds_dir / name
    files, all_assets = files_in(folder), assets(content)
    return Report(
        name=name,
        unwritten=tuple(unwritten(folder)),
        has_example=content.setting.example is not None,
        missing=tuple(missing(files, all_assets)),
        strays=tuple(strays(folder, files, all_assets)),
        wrong_picture_ids=tuple(_wrong_picture_ids(content)),
    )


def _still_to_write(texts: Sequence[Unwritten]) -> str:
    if not texts:
        return ""
    by_file: dict[str, list[Unwritten]] = defaultdict(list)
    for text in texts:
        by_file[text.file].append(text)
    lines: list[str] = []
    for file, marked in by_file.items():
        if len(marked) > _NAMED:
            lines.append(f"{file}: {len(marked)} texts")
        else:
            lines += [f"{file}, {text.place}" for text in marked]
    return _listed(f"Texts that still say {MARK}", lines, count=len(texts))


def _not_there(title: str, wanted: Sequence[Asset]) -> str:
    """The files, under what they have in common: their size, and what there is until then."""
    lines: list[str] = []
    for (size, meanwhile), alike in groupby(wanted, key=lambda one: (one.size, one.meanwhile)):
        unit = " pixels" if title.startswith("Pictures") else ""
        lines.append(f"{size}{unit}, until then {meanwhile}:")
        lines += [f"  {asset.file}" for asset in alike]
    return _listed(title, lines, count=len(wanted))


def _listed(title: str, lines: Sequence[str], count: int | None = None) -> str:
    if not lines:
        return ""
    number = len(lines) if count is None else count
    return "\n".join([f"{title} ({number}):", *(f"  {line}" for line in lines)])


def _wrong_picture_ids(content: Content) -> Iterator[str]:
    """Each piece whose `picture.id` is not its own, as after a new id for the piece alone: a page
    of a story then doesn't find its picture, and every other page shows it (ADR-0061). The id of
    another piece stops the game before this (`content.checks`)."""
    for file, kind, after, pieces in (
        ("crew.yaml", "crew", "", content.crew),
        ("items.yaml", "item", "", content.items),
        ("rites.yaml", "rite", "", content.rites),
        ("customs.yaml", "custom", "", content.customs),
        ("resting_places.yaml", "place", "", content.resting_places),
        ("challenges", "challenge", ".main", content.challenges),
    ):
        for piece in pieces.values():
            right = f"{kind}.{piece.id}{after}"
            if piece.picture.id != right:
                where = file if file.endswith(".yaml") else f"{file}/{piece.id}.yaml"
                yield f"{where}, {piece.id}: write {right} in place of {piece.picture.id}"
