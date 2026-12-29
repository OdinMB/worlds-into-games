"""What lies in a world's `pictures/` and `sounds/`, held against what the game looks for there
(`world_kit.assets`). A misnamed file is no error in the game, which shows a drawing or stays silent
(ADR-0061, ADR-0063), so it has to be pointed out here."""

from collections.abc import Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path, PurePosixPath

from worlds_into_games.world_kit.assets import Asset

__all__ = ["Stray", "files_in", "missing", "strays"]

_FOLDERS = ("pictures", "sounds")
# What an operating system leaves behind.
_NOBODYS = {"thumbs.db", "desktop.ini"}
_PNG = b"\x89PNG\r\n\x1a\n"
# How alike two names have to be, from 0 to 1, for one to be taken for a slip of the other.
_ALIKE = 0.7


@dataclass(frozen=True)
class Stray:
    """A file that does nothing, or not what its name says, and why."""

    file: str
    why: str


def files_in(folder: Path) -> list[str]:
    """The files in the world's `pictures/` and `sounds/`, by their paths in its `folder`, in the
    spelling they have on the disk: Windows and macOS find a file under any, a server only under
    its own."""
    found = (path.relative_to(folder) for path in folder.rglob("*") if path.is_file())
    return sorted(
        path.as_posix()
        for path in found
        if path.parts[0].lower() in _FOLDERS
        and not path.name.startswith(".")
        and path.name.lower() not in _NOBODYS
    )


def missing(files: Sequence[str], assets: Sequence[Asset]) -> list[Asset]:
    """The assets without a file, but for those the game never asks for."""
    there = set(files)
    return [asset for asset in assets if not asset.optional and there.isdisjoint(asset.files)]


def strays(folder: Path, files: Sequence[str], assets: Sequence[Asset]) -> list[Stray]:
    """Every file of the world in `folder` that the game does not use or cannot read."""
    wanted = missing(files, assets)
    found: list[Stray] = []
    for file in files:
        why = _unused(file, files, assets, wanted) or _unreadable(folder, file)
        if why is not None:
            found.append(Stray(file, why))
    return found


def _unused(
    file: str, files: Sequence[str], assets: Sequence[Asset], wanted: Sequence[Asset]
) -> str | None:
    for asset in assets:
        if file in asset.files:
            better = next(one for one in asset.files if one in files)
            return None if better == file else f"not shown, since {better} is there too"
    for asset in assets:
        for right in asset.files:
            if file.lower() == right and right in files:
                return f"not used, since {right} is there too"
            if file.lower() == right:
                return f"call it {right}, since upper and lower case count once the game is online"
    stem = str(PurePosixPath(file).with_suffix("")).lower()
    for asset in assets:
        if stem == asset.stem:
            return f"the game can't use this kind of file here; it looks for {_either(asset.files)}"
    near = _nearest(PurePosixPath(stem), wanted)
    if near is not None:
        return f"belongs to nothing in this world; did you mean {near.file}?"
    return "belongs to nothing in this world"


def _nearest(stem: PurePosixPath, wanted: Sequence[Asset]) -> Asset | None:
    """The missing asset whose name is most like the file's, in the same folder before others."""

    def alike(asset: Asset) -> tuple[float, bool]:
        right = PurePosixPath(asset.stem)
        ratio = SequenceMatcher(None, stem.name, right.name).ratio()
        return ratio, stem.parent == right.parent

    same_kind = [asset for asset in wanted if asset.stem.split("/")[0] == stem.parts[0]]
    best = max(same_kind, key=alike, default=None)
    return best if best is not None and alike(best)[0] >= _ALIKE else None


def _unreadable(folder: Path, file: str) -> str | None:
    """The tab's icon is read for its size, so a file of another kind stops the page or gives the
    tab a nonsense size (`client/world/plugin.ts`)."""
    if file != "pictures/icon.png":
        return None
    with (folder / file).open("rb") as icon:
        if icon.read(len(_PNG)) == _PNG:
            return None
    return "is no PNG, whatever its name says; save it as one"


def _either(files: Sequence[str]) -> str:
    names = [PurePosixPath(file).name for file in files]
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} or {names[-1]}"
