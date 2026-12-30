"""A ready prompt for each picture and sound a world has no file for yet, to paste into any tool
that makes them. The game's tools call none themselves."""

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from worlds_into_games.content.book import Book, ColourName, LookName
from worlds_into_games.world_kit.assets import Asset
from worlds_into_games.world_kit.unwritten import MARK

__all__ = ["PAPERS", "PROMPTS_FILE", "prompts", "ready"]

# In the world's folder; git ignores it.
PROMPTS_FILE = Path("prompts.md")

# The paper of the book itself, as it is in `client/src/index.css` where a world sets no colours.
PAPERS: dict[ColourName, str] = {
    "umber": "#3a281e",
    "mid": "#7c5a3c",
    "far": "#b08a5e",
    "ochre": "#e2b57a",
    "sand": "#efddbc",
    "terracotta": "#b4532a",
}
_SOUND = "Recorded close and dry, with real objects and natural instruments; nothing electronic."


def ready(asset: Asset) -> bool:
    """Whether the texts its prompt is made of are written."""
    return MARK not in asset.name and MARK not in asset.shows


def prompts(name: str, book: Book, wanted: Sequence[Asset]) -> str:
    """The file for the world called `name`: a prompt for each of the assets `wanted`, in the style
    its `book` asks for, and the names of those whose texts are still to be written."""
    parts = [_introduction(name)]
    for title, kind in (("Pictures", "picture"), ("Sounds", "sound")):
        chosen = [asset for asset in wanted if asset.kind == kind and ready(asset)]
        if chosen:
            parts += [f"## {title}", *(_entry(asset, book) for asset in chosen)]
    unready = [asset for asset in wanted if not ready(asset)]
    if unready:
        listed = "\n".join(f"- {asset.file}" for asset in unready)
        parts += ["## No prompt yet", f"Their texts still say {MARK}.", listed]
    return "\n\n".join(parts) + "\n"


def _introduction(name: str) -> str:
    return (
        f"# Prompts for the pictures and sounds of {name}\n\n"
        "Paste a prompt into a tool that makes pictures or sounds, and save what you get under the "
        f"name above it, in `worlds/{name}/`; make a folder that isn't there. The game finds it by "
        "that name. A picture you get as a PNG is as good: end its name in `.png`.\n\n"
        f"`npm run world -- prompts {name}` writes this file anew, with what is still missing by "
        "then. So change nothing here: a prompt is made of the world's own texts, and of "
        "`picture_style` and `sound_style` in `book.yaml`."
    )


def _entry(asset: Asset, book: Book) -> str:
    if asset.kind == "picture":
        style, needs = book.picture_style or _STYLES[book.look](book), _picture_needs(asset)
    else:
        style, needs = book.sound_style or _SOUND, f"Length: {asset.size}."
    prompt = f"{style}\n\n{asset.shows}\n\n{needs}"
    return f"### {asset.file}\n\n{asset.name}\n\n```text\n{prompt}\n```"


def _paper_style(book: Book) -> str:
    """That of the drawings the game shows until then."""
    colour = {**PAPERS, **book.palette}
    return (
        "A cut-paper illustration like the stage of a paper theatre: three or four layers of "
        f"tinted handmade paper, the nearest {colour['umber']}, behind it {colour['mid']}, "
        f"{colour['far']}, {colour['ochre']} and {colour['sand']}, with a little "
        f"{colour['terracotta']} as the only strong colour. Faint paper fibre, torn edges, small "
        "soft shadows between the layers, light from the upper left. No outlines, no gradients, no "
        "gloss, no pure black."
    )


def _poster_style(book: Book) -> str:
    colour = book.palette
    return (
        "A mid-century film poster printed in few flat inks: big, simple, angular shapes with "
        f"straight edges, in {colour['umber']}, {colour['far']}, {colour['ochre']} and "
        f"{colour['sand']}, with {colour['terracotta']} for what matters most. One source of "
        "light, which falls as a plain beam and throws long shadows with hard edges. A thin "
        f"{colour['sand']} edge all round, since the page behind is {colour['kraft']}. No "
        "outlines, no torn edges, no gradients, no soft shadows, no gloss."
    )


# The style of a world that names none, for each look.
_STYLES: Mapping[LookName, Callable[[Book], str]] = {
    "paper": _paper_style,
    "poster": _poster_style,
}


def _picture_needs(asset: Asset) -> str:
    if asset.file.endswith(".jpg"):
        return f"{asset.size} pixels, filled to the edges, saved as a JPEG."
    return (
        "One cut-out on a transparent background, whole, with clear margins, no border, no words. "
        f"{asset.size} pixels, saved as {' or '.join(e.upper() for e in asset.endings[:2])}."
    )
