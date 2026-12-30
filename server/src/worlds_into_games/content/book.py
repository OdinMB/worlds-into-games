"""How a world's book looks and speaks (`book.yaml`): its title, the game's own sentences in the
world's words, its look and colours, its loops, and the styles its pictures and sounds are made in.

The arbiter is told none of it (that is `setting.yaml`), and it stays out of the content hash, so
rewording a button changes no stored run (ADR-0060). Every field has a neutral default, and they all
live here. Whole sentences only: no noun of a world's is ever put into a sentence of the engine's.
"""

import re
from collections.abc import Callable, Mapping
from typing import Annotated, Literal

from pydantic import AfterValidator, BeforeValidator, Field, StringConstraints, model_validator

from worlds_into_games.content.fields import Address, Host, Line, Strict, Text
from worlds_into_games.content.problems import Problem
from worlds_into_games.content.reading import document_in, validated

__all__ = [
    "BOOK_FILE",
    "Book",
    "BookWords",
    "ColourName",
    "LookName",
    "Loop",
    "Loops",
    "default_title",
    "read_book",
]

BOOK_FILE = "book.yaml"

# --- the kinds of text ----------------------------------------------------------------------------


def _taking(*names: str) -> Callable[[str], str]:
    """Checks a sentence that may hold the placeholders `names`, each as `{name}`, and no other
    brace: one the client does not fill would stand on the page as it is written."""
    taken = [f"{{{name}}}" for name in names]

    def check(text: str) -> str:
        rest = text
        for placeholder in taken:
            rest = rest.replace(placeholder, "")
        if re.search(r"[{}]", rest):
            takes = f"it takes {', '.join(taken)}" if taken else "it takes none"
            raise ValueError(f"holds a placeholder this sentence does not take; {takes}")
        return text

    return check


Sentence = Annotated[Line, AfterValidator(_taking())]
PlaceSentence = Annotated[Line, AfterValidator(_taking("place"))]
MemberSentence = Annotated[Line, AfterValidator(_taking("name"))]


def _written_colour(value: object) -> object:
    if value is None:
        raise ValueError(
            "is empty: write the colour in quotes, as in '#3a281e', since YAML reads a # without "
            "them as the start of a comment"
        )
    if isinstance(value, str) and not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(
            f"must be # and six digits or letters a to f, as in '#3a281e', not {value!r}"
        )
    return value


Colour = Annotated[str, BeforeValidator(_written_colour), StringConstraints(to_lower=True)]
# The palette of `client/src/index.css`, whose values stand where neither a world nor its look sets
# one.
ColourName = Literal[
    "umber", "mid", "far", "sand", "ochre", "terracotta", "kraft", "soot", "sage", "pale"
]

# The looks a world may pick, each a folder of `client/src/looks/` (ADR-0066).
LookName = Literal["paper", "poster"]
# The colours a look brings along: none for paper, whose are the palette's.
LOOK_COLOURS: Mapping[LookName, Mapping[ColourName, str]] = {
    "paper": {},
    # Terracotta is dark enough to be read on sand, and far for pale words on it: each pair of
    # words and paper has 4.5 to 1 (client/src/looks/contrast.test.ts).
    "poster": {
        "umber": "#161f3d",
        "mid": "#4b5270",
        "far": "#3a777e",
        "sand": "#f4ead2",
        "ochre": "#f2b63c",
        "terracotta": "#bf3825",
        "kraft": "#202c54",
        "soot": "#141a30",
        "sage": "#24605f",
        "pale": "#fff8e6",
    },
}

# --- the book -------------------------------------------------------------------------------------


class _Defaulted(Strict):
    """A part of the file in which a key with nothing after it counts as left out, so that every
    line under `words:` may be deleted or commented out and the key stay."""

    @model_validator(mode="before")
    @classmethod
    def _without_empty_keys(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data
        return {
            key: value
            for key, value in data.items()
            if value is not None or key not in cls.model_fields
        }


class BookWords(_Defaulted):
    """The game's own sentences. The defaults fit any world."""

    # While the server wakes, and when an answer or a run is lost.
    slow_to_wake: Sentence = "The game is slow to wake. This can take a minute."
    not_reached: Sentence = "That did not arrive. Try it again."
    place_lost: Sentence = (
        "The book could not find your place. Choose a new crew, or reload the page to look again."
    )
    loading: Sentence = (
        "The game is still waking. Choose your five; you can begin in a minute or so."
    )
    loading_wait: Sentence = "Wait until the game is awake"

    # The crew between encounters, and what they have with them.
    between: Sentence = "between two encounters"
    camp_alt: Sentence = "Where the crew wait between encounters"
    left_behind: Sentence = "left behind"
    leaves_behind: Sentence = "Leaves it behind"
    carries: Sentence = "What the Crew Carry"
    carries_nothing: Sentence = "The crew carry nothing."
    # The tab of the page with the rites and the customs, whose names setting.yaml gives: None joins
    # the two, and a world with long ones writes something shorter.
    rites_and_customs: Sentence | None = None

    # What lies ahead, and where the crew are on the way there.
    ahead: Sentence = "Heard of what lies ahead"
    ahead_nothing: Sentence = "Nothing heard yet of what lies ahead."
    ahead_used_up: Sentence = "nothing is left to find out about what lies ahead"
    here: Sentence = "You are here"
    end_mark: Sentence = "the end"
    end_mark_hint: Sentence | None = None
    company_alt: Sentence = "The crew on their way"
    go_on: Sentence = "On to what comes next"
    rehearsal_epilogue: Sentence = "There is more to come beyond the threshold."

    # The two ends of a run.
    arrived_title: Sentence = "The End"
    arrived: Sentence = "The crew have made it to the end."
    arrived_member: MemberSentence = "{name} is there at the end."
    failed_title: Sentence = "It Ends Here"
    failed: PlaceSentence = "Too few can go on. It ends at {place}."
    failed_member: MemberSentence = "{name} could still go on."
    # Once the player has saved the run's story as a file, or could not; `play_link` is the link to
    # the game in that file.
    kept: Sentence = "The story is saved. Look for it among your downloads."
    keep_failed: Sentence = "The story did not arrive whole, so nothing was saved. Try it again."
    play_link: Sentence = "Play it yourself"

    # Settings.
    keep_run: Sentence = "Keep playing this run"
    end_run: Sentence = "Ends this run, and you choose a new crew."
    sound_kinds: Sentence = "Music and effects"
    music: Sentence = "Music"


class Loop(_Defaulted):
    """A loop's exact length in seconds, for a file that carries half a second of itself at each end
    (ADR-0057); none for a file as any tool makes it."""

    seconds: float | None = Field(default=None, gt=0, allow_inf_nan=False)


class Loops(_Defaulted):
    road: Loop = Loop()
    reading: Loop = Loop()
    background: Loop = Loop()


class Book(_Defaulted):
    """One world's book. What is None has no neutral wording: the page then leaves it out."""

    title: Sentence
    # For search engines, and for the preview a shared link shows, with its picture described.
    description: Sentence | None = None
    share_description: Sentence | None = None
    share_alt: Sentence | None = None
    # Where the game is hosted alone; the owner's site has its own (client/world/site.ts).
    host: Host | None = None
    # Where a game alone links its source code.
    source_url: Address = "https://github.com/OdinMB/worlds-into-games"
    words: BookWords = BookWords()
    look: LookName = "paper"
    # The world's own colours; `palette` is what its book is drawn in.
    colours: dict[ColourName, Colour] = Field(default_factory=dict[ColourName, Colour])
    loops: Loops = Loops()
    # How the world's pictures and sounds are to be made, for whoever makes them.
    picture_style: Text | None = None
    sound_style: Text | None = None

    @property
    def palette(self) -> dict[ColourName, str]:
        """The colours of the book's look with the world's own over them; one that neither sets is
        the client's (`client/src/index.css`)."""
        return {**LOOK_COLOURS[self.look], **self.colours}


def default_title(name: str) -> str:
    """The title of the world whose folder is called `name`, where its book gives none."""
    return name.replace("_", " ").title()


def read_book(name: str, files: Mapping[str, bytes], problems: list[Problem]) -> Book | None:
    """The book of the world whose folder is called `name`, from its `book.yaml` among `files`, or
    all defaults without one; None after adding every problem in it. The title falls back to the
    folder's name in words."""
    document: object = {}
    if BOOK_FILE in files:
        document = document_in(BOOK_FILE, files[BOOK_FILE], problems, when_empty={})
        if document is None:
            return None
    if isinstance(document, dict) and document.get("title") is None:
        document = {**document, "title": default_title(name)}
    return validated(Book, document, BOOK_FILE, "", problems)
