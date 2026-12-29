"""Which games the owner's site has (`worlds/site.json`; ADR-0064): a list, each entry a world's
folder and the address its game is played at. A server that is told no world (`SETTING`) holds
these; the addresses are the client's (`client/world/site.ts`)."""

from pathlib import Path
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from worlds_into_games.settings import PLAIN_NAME, is_plain_name

__all__ = ["site_worlds"]

_SITE_FILE = "site.json"


def _plain(value: str) -> str:
    if not is_plain_name(value):
        raise ValueError(f"must be a world's folder: {PLAIN_NAME}")
    return value


class _Game(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    world: Annotated[str, AfterValidator(_plain)]
    path: str


_GAMES = TypeAdapter(Annotated[tuple[_Game, ...], Field(min_length=1)])


def site_worlds(worlds_dir: Path) -> tuple[str, ...]:
    """The folders of the site's worlds in `worlds_dir`, in the order its `site.json` names them;
    `ValueError` where there is no such file, or none that names each world once."""
    path = worlds_dir / _SITE_FILE
    try:
        text = path.read_bytes()
    except FileNotFoundError:
        raise ValueError(
            f"there is no {path.absolute()}, which names the site's games: WORLDS_DIR must name "
            "the folder of worlds, or SETTING one world of it to play alone"
        ) from None
    try:
        worlds = tuple(game.world for game in _GAMES.validate_json(text))
    except ValidationError as error:
        raise ValueError(f"{path} does not read as the site's games: {error}") from error
    if len(set(worlds)) < len(worlds):
        raise ValueError(f"{path} names a world twice: {', '.join(worlds)}")
    return worlds
