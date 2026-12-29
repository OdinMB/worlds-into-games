"""Every picture and sound a world can have: the file the client looks for, what it is to show, and
what the game does without it. The client finds each by its name alone
(`client/src/world/pictures.ts`, `client/src/audio/files.ts`, `client/world/plugin.ts`); tests on
both sides hold this list to what it reaches, on Salt Caravan's files."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal

from worlds_into_games.content.library import Content

__all__ = ["Asset", "assets"]

# In the order the client looks for them.
_PICTURE = ("webp", "png", "svg")

_SQUARE = "1024 x 1024"
_WIDE = "1536 x 1024"
_STANDING = "1024 x 1536"


@dataclass(frozen=True)
class Asset:
    """One picture or sound: its path in the world's folder without the ending, the endings the game
    looks for, the best first, and its size in pixels or its length."""

    kind: Literal["picture", "sound"]
    stem: str
    endings: tuple[str, ...]
    size: str
    # What it is of, and what is to be seen or heard, for whoever makes it.
    name: str
    shows: str
    # What a player sees or hears without it.
    meanwhile: str
    # Never asked for: the game is as good without it.
    optional: bool = False

    @property
    def files(self) -> tuple[str, ...]:
        """Its file under each ending."""
        return tuple(f"{self.stem}.{ending}" for ending in self.endings)

    @property
    def file(self) -> str:
        """Its file at its best."""
        return self.files[0]


def assets(content: Content) -> tuple[Asset, ...]:
    """Every picture and sound the game shows and plays in this world, pictures first."""
    return (*_pieces(content), *_book(content), *_page(content), *_sounds(content))


def _picture(stem: str, size: str, name: str, shows: str, meanwhile: str) -> Asset:
    return Asset("picture", f"pictures/{stem}", _PICTURE, size, name, shows, meanwhile)


def _pieces(content: Content) -> Iterator[Asset]:
    for member in content.crew.values():
        shows = f"A full-length standing figure of {member.name}. {member.picture.description}"
        meanwhile = "a paper figure with the member's initial"
        yield _picture(f"crew/{member.id}", _STANDING, member.name, shows, meanwhile)
    for item in content.items.values():
        shows = f"{item.picture.description} The thing alone: no people, no hands."
        yield _picture(f"items/{item.id}", _SQUARE, item.name, shows, "a tied bundle")
    for member in content.crew.values():
        for trait in member.traits:
            # A trait has no description of a picture. It is shown very small.
            shows = (
                f"A small emblem for a person's gift called “{trait.name}”: {trait.gift} One "
                "object with a clear outline that stands for it: no people, no words."
            )
            name = f"{trait.name}, a gift of {member.name}"
            yield _picture(f"gifts/{trait.id}", _SQUARE, name, shows, "a star")
    for kind, pieces, meanwhile in (
        ("rites", content.rites, "a bowl"),
        ("customs", content.customs, "a knot"),
    ):
        for piece in pieces.values():
            shows = f"{piece.picture.description} One clear subject, readable when small."
            yield _picture(f"{kind}/{piece.id}", _SQUARE, piece.name, shows, meanwhile)
    for challenge in content.challenges.values():
        shows = challenge.picture.description
        meanwhile = "a doorway with light in it"
        yield _picture(f"challenges/{challenge.id}", _WIDE, challenge.name, shows, meanwhile)
    for place in content.resting_places.values():
        shows = place.picture.description
        yield _picture(f"places/{place.id}", _WIDE, place.name, shows, "a table with a lamp")


def _book(content: Content) -> Iterator[Asset]:
    """The pictures of the book itself, which no piece of the world describes: a world's own words
    for them, or the engine's."""
    words = content.setting.book.words
    world = _world_of(content)
    for name, size, title, shows, meanwhile in (
        ("camp", _WIDE, "Between encounters", f"{words.camp_alt}, {world}.", "a table with a lamp"),
        (
            "company",
            "3072 x 1024",
            "The crew on their way",
            f"{words.company_alt}, {world}: a long low strip with small figures.",
            "three paper figures",
        ),
        (
            "set-out",
            _WIDE,
            "Setting out",
            f"A crew setting out together, {world}, seen from the side and walking to the right.",
            "three paper figures",
        ),
        (
            "arch",
            _WIDE,
            "The frame of the stage",
            f"The frame of a toy theatre's stage, {world}: two posts and a lintel, seen from the "
            "front, alike on both sides, empty in the middle and at the bottom.",
            "a plain frame",
        ),
        (
            "token",
            _SQUARE,
            "An action at a resting place",
            f"One small thing that stands for something still to be done, {world}, such as a lamp "
            "that is lit. The game shows it grey once it is used up.",
            "a paper disc",
        ),
        (
            "here-mark",
            _SQUARE,
            f"“{words.here}” on the drawing of the road",
            f"A sign for the place where the crew are, {world}: one bold shape, readable at the "
            "size of a letter.",
            "a pin",
        ),
        (
            "rest-mark",
            _SQUARE,
            "A resting place on the drawing of the road",
            f"A sign for a place to rest, {world}: one bold shape, readable at the size of a "
            "letter.",
            "a bench",
        ),
        (
            "end-mark",
            _SQUARE,
            f"“{words.end_mark}” on the drawing of the road",
            f"A sign for the place where the way ends, “{words.end_mark}”, {world}: one bold "
            "shape, readable at the size of a letter.",
            "a flag",
        ),
    ):
        yield _picture(f"book/{name}", size, title, shows, meanwhile)


def _page(content: Content) -> Iterator[Asset]:
    """The files of the page around the book."""
    book = content.setting.book
    icon = (
        f"The icon of a game, {_world_of(content)}: one bold simple shape that is readable at the "
        "size of a letter."
    )
    drawn = "a small open book, unless there is an icon.ico"
    yield Asset("picture", "pictures/icon", ("png",), "512 x 512", "The tab's icon", icon, drawn)
    # For old browsers, and for the home screen of an Apple phone.
    for stem, ending, size in (
        ("pictures/icon", "ico", "16 x 16 to 48 x 48"),
        ("pictures/icon-touch", "png", "180 x 180"),
    ):
        yield Asset("picture", stem, (ending,), size, "The icon again", icon, drawn, optional=True)
    shows = book.share_alt or f"The crew, {_world_of(content)}, beside the words “{book.title}”."
    meanwhile = "words alone in a shared link"
    if book.host is None:
        meanwhile += ", which can't show a picture before book.yaml has a host"
    yield Asset(
        "picture", "pictures/share", ("jpg",), "1200 x 630", "A shared link", shows, meanwhile
    )


def _sounds(content: Content) -> Iterator[Asset]:
    world = _world_of(content)
    loop = "about a minute"
    for stem, length, name, hears in (
        (
            "music/road",
            loop,
            "Music for the road",
            f"Instrumental music for a crew on their way, {world}: steady and a little lively. It "
            "plays again and again, so it neither begins nor ends with a flourish.",
        ),
        (
            "music/reading",
            loop,
            "Music for reading",
            f"Quiet instrumental music to read a story by, {world}: slow and sparse. It plays "
            "again and again, so it neither begins nor ends with a flourish.",
        ),
        (
            "music/background",
            "about half a minute",
            "What is always heard",
            f"The sound of the place itself, {world}, such as wind, rain or a street far away: no "
            "music, no single noise that stands out. It runs softly under everything.",
        ),
        (
            "set-out",
            "2 to 3 seconds",
            "Setting out",
            f"A crew setting out together, {world}: steps, and what they carry.",
        ),
    ):
        yield _sound(stem, length, name, hears)
    for member in content.crew.values():
        hears = (
            f"One short sound that belongs to {member.name}, {member.old_trade}, and to what they "
            f"hold, without a voice. This is what they look like: {member.picture.description}"
        )
        yield _sound(f"crew/{member.id}", "1 to 2 seconds", f"{member.name} is chosen", hears)
    for challenge in content.challenges.values():
        hears = f"What is heard on coming upon this, without a voice: {challenge.opening}"
        yield _sound(f"encounters/{challenge.id}", "3 to 5 seconds", challenge.name, hears)


def _sound(stem: str, length: str, name: str, hears: str) -> Asset:
    return Asset("sound", f"sounds/{stem}", ("mp3",), length, name, hears, "silence")


def _world_of(content: Content) -> str:
    """The world in half a sentence, for what nothing in it describes: its title, and the first
    sentence of the book's description."""
    book = content.setting.book
    first = "" if book.description is None else book.description.split(". ")[0].rstrip(".")
    about = f" ({first})" if first else ""
    return f"in the world of “{book.title}”{about}"
