"""How much an episode may hold and an encounter may cost: the numbers the server holds an episode
to (`arbiter.enforce`, `arbiter.consequences`), and how the judge is told them.

`arbiter.prompt` and the answer's form (`arbiter.episode`) take their numbers from here, so the
judge is never told another limit than the server keeps. A change of one therefore changes the
prompt: `test_prompt_snapshots.py` fails, and the arbiter needs its bake-off again. The numbers are
to be tuned by simulation, but for the three turns, which belong to the game.
"""

from collections.abc import Callable

__all__ = [
    "MAX_BEATS_PER_TURN",
    "MAX_DECIDING_LINES",
    "MAX_NEW_WOUNDS_FOR_CREW",
    "MAX_NEW_WOUNDS_PER_MEMBER",
    "MAX_PICTURES_PER_BEAT",
    "TURNS",
    "WOUNDS_TO_LOSE",
    "ordinal",
    "spelled",
    "up_to",
]

TURNS = 3
MAX_BEATS_PER_TURN = 5
MAX_PICTURES_PER_BEAT = 2
MAX_DECIDING_LINES = 3

# New bad wounds one member may take in an encounter when two or more step forward.
MAX_NEW_WOUNDS_PER_MEMBER = 1
# New bad wounds the whole crew may take in an encounter; a grave wound is not counted.
MAX_NEW_WOUNDS_FOR_CREW = 2
# A member holding this many unscarred wounds is Lost: assembly refuses a Lost member, and after
# an encounter `arbiter.consequences.members_lost` applies the same count to held plus new wounds.
WOUNDS_TO_LOSE = 2

_SPELLED = ("one", "two", "three", "four", "five", "six")
_ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth")


def spelled(count: int) -> str:
    return _SPELLED[count - 1]


def ordinal(count: int) -> str:
    return _ORDINALS[count - 1]


def up_to(most: int, say: Callable[[int], str] = str) -> str:
    """At least one and at most `most`: "1 or 2", "1 to 5", or in words with `say=spelled`."""
    if most == 1:
        return say(1)
    return f"{say(1)} {'or' if most == 2 else 'to'} {say(most)}"
