"""Shared builders for the arbiter tests: the fixture content, loaded once, setups on it, and
episodes as a model would send them.

The setups name fixture ids only. Each builder returns a fresh structure, so a test may change it
freely before turning it into an `EncounterSetup` or an `Episode`.
"""

import copy
from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import Any

from narrative_rogue.arbiter.encounter import Encounter, EncounterSetup, assemble_encounter
from narrative_rogue.arbiter.episode import Episode
from narrative_rogue.content.loader import Content, load_content
from narrative_rogue.content.models import ConsequenceEntry, Effect, Severity

FIXTURE = Path(__file__).parent / "fixtures" / "content"

# Setup data as an eval case would write it in YAML: untyped by nature.
SetupData = dict[str, Any]


@cache
def fixture_content() -> Content:
    return load_content(FIXTURE)


# The Singing Dune with every kind of piece in play. Rolled: the first asks (a voice, whose entry
# is a `rest`), the first forbids (whistling, which Idris's work-song can cross; its grave entry is
# a `lost`) and the first third variant (the one with a vignette, and no entries). Idris is weary
# and steps forward, so he arrives Spent; Nadira is weary in the back row. Hasna holds the wound
# the hook needs, which is also the card the core bad wound lays; Tariq carries a scar. The clue on
# asks is true, the clue on forbids-running is false, the rumour points at asks-silence (not
# rolled, so false), and the third slot was scouted.
_DUNE: SetupData = {
    "challenge": "singing-dune",
    "rolled": {
        "asks": "singing-dune-asks-a-voice",
        "forbids": "singing-dune-forbids-whistling",
        "third": "singing-dune-sings-for-the-buried",
    },
    "conditions": ["hot-wind", "deep-night"],
    "hook": "singing-dune-knows-sand-in-the-lungs",
    "hook_subject": "hasna",
    "roster": [
        {"member": "hasna", "wounds": ["sand-in-the-lungs"]},
        {"member": "idris", "weary": True},
        {"member": "nadira", "weary": True},
        {"member": "tariq", "scars": ["rope-hard-hands"]},
    ],
    "beliefs": {
        "clues": ["singing-dune-clue-hums-back", "singing-dune-clue-torn-sandal"],
        "rumours": ["singing-dune-rumour-shut-mouths"],
        "scouted": ["third"],
    },
    "loadout": {
        "forward": [
            {"member": "idris", "stance": "distract", "items": ["blue-bead", "iron-needle"]},
            {"member": "tariq", "stance": "lead", "items": ["salt-cake"]},
        ],
        "rite": "ask-leave-at-sunset",
        "customs": ["we-pour-the-first-water"],
    },
}

# The Broker of the White Pan, with the item hook: Nadira carries the brass scales it names.
_BROKER: SetupData = {
    "challenge": "salt-pan-broker",
    "rolled": {
        "asks": "salt-pan-broker-asks-full-measure",
        "forbids": "salt-pan-broker-forbids-touching-the-scales",
        "third": "salt-pan-broker-holds-nothing",
    },
    "hook": "salt-pan-broker-knows-its-scales",
    "hook_subject": "nadira",
    "roster": [
        {"member": "hasna"},
        {"member": "idris"},
        {"member": "nadira"},
        {"member": "tariq"},
    ],
    "loadout": {
        "forward": [
            {"member": "nadira", "stance": "bargain", "items": ["brass-scales"]},
            {"member": "hasna", "stance": "watch", "items": []},
        ],
        "customs": [],
    },
}


def dune_setup() -> SetupData:
    return copy.deepcopy(_DUNE)


def broker_setup() -> SetupData:
    return copy.deepcopy(_BROKER)


def forward(*members: str) -> list[dict[str, Any]]:
    """A loadout's forward list: the named members with the dune setup's stances and items for
    Idris and Tariq, and none for anyone else."""
    carried = {"idris": ["blue-bead", "iron-needle"], "tariq": ["salt-cake"]}
    return [
        {"member": member, "stance": "shield", "items": carried.get(member, [])}
        for member in members
    ]


def assemble(data: SetupData) -> Encounter:
    return assemble_encounter(fixture_content(), EncounterSetup.model_validate(data))


def dune_encounter(*members: str) -> Encounter:
    """The dune setup with the named members stepping forward (Idris and Tariq by default)."""
    data = dune_setup()
    if members:
        data["loadout"]["forward"] = forward(*members)
    return assemble(data)


# --- a consequence list long enough for every consequence rule ------------------------------------

# A fixture list holds one bad wound and no item-lost, so the caps and the item rule need more:
# these join the dune's core list in `listed_dune`.
CUT, DEBT, TOUCH = "dune-cut", "dune-debt", "dune-touch"
# Two more bad wounds whose cards another entry lays too: CUT's, and the grave running wound's.
SCRAPE, LEG_CAUGHT = "dune-scrape", "dune-leg-caught"
SAND_TAKES, WIND_TAKES = "dune-sand-takes", "dune-wind-takes"
DOZE = "dune-doze"  # a second rest


def extra(entry_id: str, severity: Severity, effect: Effect, **named: str) -> ConsequenceEntry:
    return ConsequenceEntry.model_validate(
        {
            "id": entry_id,
            "severity": severity,
            "effect": effect,
            "name": "It happens.",
            "when": "It is earned.",
            **named,
        }
    )


EXTRAS = (
    extra(CUT, "bad", "wound", card="cracked-hands"),
    extra(DEBT, "bad", "wound", card="owes-a-favour"),
    extra(TOUCH, "bad", "wound", card="touched-by-the-unseen"),
    extra(SCRAPE, "bad", "wound", card="cracked-hands"),
    extra(LEG_CAUGHT, "bad", "wound", card="singing-dune-half-buried"),
    extra(SAND_TAKES, "bad", "item-lost"),
    extra(WIND_TAKES, "bad", "item-lost"),
    extra(DOZE, "good", "rest"),
)


def listed_dune(*members: str, forbids: str = "singing-dune-forbids-whistling") -> Encounter:
    """The dune with the named members forward, `forbids` rolled, and `EXTRAS` on its list."""
    data = dune_setup()
    data["rolled"]["forbids"] = forbids
    data["loadout"]["forward"] = forward(*members)
    built = assemble(data)
    core = built.challenge.model_copy(
        update={"consequences": (*built.challenge.consequences, *EXTRAS)}
    )
    return built.model_copy(update={"challenge": core})


# --- episodes, as JSON-shaped data ---------------------------------------------------------------

# Episode data as a model sends it: untyped until validated.
EpisodeData = dict[str, Any]


def liability(member: str, source: str, *, crosses_forbids: bool = True) -> dict[str, Any]:
    """A fired cost, for a turn's `fired`."""
    return {
        "member": member,
        "source": source,
        "crosses_forbids": crosses_forbids,
        "reason": "It fired.",
    }


def judged(
    consequence: str | None = None,
    target: str | None = None,
    *,
    fired: Sequence[dict[str, Any]] = (),
    acted: Sequence[str] = (),
    ask: str = "partly",
) -> dict[str, Any]:
    """One turn of the judgement, ending with `consequence` on `target` (none by default)."""
    return {
        "summary": "A turn.",
        "acted": list(acted),
        "fired": list(fired),
        "ask": ask,
        "consequence": consequence,
        "target": target,
        "reason": "It followed from the facts.",
    }


def beat(actor: str = "idris", line: str = "He hums the dune's note.") -> dict[str, Any]:
    return {
        "actor": actor,
        "action": "steps up",
        "target": None,
        "item": None,
        "lights": [],
        "line": line,
        "pictures": ["challenge.singing-dune.main"],
        "close_up": None,
    }


def episode_data(
    turns: Sequence[dict[str, Any]] = (), *, spent: Sequence[str] = ()
) -> EpisodeData:
    """An episode with the given judged turns (three that end with none by default), the items
    `spent` on the ask (none by default) and one plain beat per narrated turn."""
    judged_turns = list(turns) or [judged(), judged(), judged()]
    return {
        "judgement": {
            "pieces": [{"piece": "blue-bead", "effect": "helps", "reason": "It was offered."}],
            "spent_on_ask": list(spent),
            "turns": judged_turns,
            "deciding": ["The bead was taken as a fair coin."],
        },
        "turns": [
            {"title": f"Turn {number}", "beats": [beat(line=f"Beat of turn {number}.")]}
            for number in range(1, len(judged_turns) + 1)
        ],
        "aftermath": {
            "epilogue": "The dune falls quiet behind them.",
            "picture": "challenge.singing-dune.main",
            "debrief": [{"member": "idris", "line": "It liked my humming."}],
        },
    }


def make_episode(turns: Sequence[dict[str, Any]] = (), *, spent: Sequence[str] = ()) -> Episode:
    return Episode.model_validate(episode_data(turns, spent=spent))


def staged_for(data: EpisodeData, encounter: Encounter) -> EpisodeData:
    """The episode's story told by the encounter's first forward member on its main plate, with
    no piece assessed, so that on any encounter only its judged turns can need repair."""
    actor = encounter.forward[0].id
    for turn in data["turns"]:
        turn["beats"] = [{**beat(actor), "pictures": [encounter.main_plate]}]
    data["aftermath"]["picture"] = encounter.main_plate
    data["aftermath"]["debrief"] = [{"member": actor, "line": "We got through."}]
    data["judgement"]["pieces"] = []
    return data
