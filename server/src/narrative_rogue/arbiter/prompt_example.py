"""The worked example the arbiter's system prompt shows: an example-only encounter and a legal
episode for it.

The encounter is built as the real model and rendered by `render_encounter`, so the example's
input reads exactly like a real user message. Its challenge, crew, items, custom, condition,
wound cards and pictures exist only here (`ex-` ids). Its stances and consequence kinds are
copies of the shipped content's (`stances.yaml`, `consequences.yaml`), held equal to it by
`test_arbiter_prompt.py`, so a content edit fails a test until the copy here follows it. That
test file also checks that the episode, as the prompt shows it, parses and passes `enforce`
against this encounter without a correction.

The episode is a mixed result chosen to show, once each: the ask met by a committed piece that a
true clue led there, with water a forward member carries; that water-skin spent on the ask, so it
leaves the loadout without being a harm; a decisive piece lit where it acts and shown in
close-up; a fired Spent that does not cross the forbids line, while the traits this scene does
not touch stay quiet; one wound in a mixed turn as the price; the crew acting through a custom;
a reveal vignette in turn 3; and a false rumour no committed piece can act on (nobody forward
carries a stone of their own). Keep it true to the prompt's rules: it is the one whole episode
the model sees.
"""

from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import Episode

__all__ = ["EXAMPLE_ENCOUNTER", "EXAMPLE_EPISODE"]

_ANY_TURN = (1, 2, 3)

EXAMPLE_ENCOUNTER = Encounter.model_validate(
    {
        "challenge": {
            "id": "ex-thirsty-cairn",
            "name": "The Thirsty Cairn",
            "kind": "place",
            "picture": {
                "id": "challenge.ex-thirsty-cairn.main",
                "description": "A tall cairn of flat stones over a dry well, cups at its foot.",
            },
            "opening": (
                "A cairn of flat stones stands over a dry well. Its stones are damp though no "
                "rain has fallen this year, and the camels kneel and will not rise."
            ),
            "signs": (
                "Every cup left at the cairn's foot is turned upside down.",
                "The stones are cool to the touch at noon.",
            ),
            "stakes": "Pass the cairn today, or go round by the dunes, which costs an item.",
            "success_gives": "The dry well gives one night's water.",
            "third_slot_name": "What the cairn remembers",
        },
        "asks": {
            "id": "ex-thirsty-cairn-asks-a-shared-drink",
            "facts": (
                "The cairn wants a drink shared with it: water poured at its foot by someone "
                "who drinks from the same cup."
            ),
            "why": (
                "Shared water binds like shared salt: it makes the cairn a host, and a host "
                "lets its guests pass."
            ),
            "clues": (
                {
                    "id": "ex-thirsty-cairn-clue-upturned-cups",
                    "wording": "Every cup at its foot is upturned, as if someone drank and poured.",
                },
            ),
        },
        "forbids": {
            "id": "ex-thirsty-cairn-forbids-moving-stones",
            "facts": "No one may move a stone of the cairn.",
            "why": "Each stone is a traveller's promise, and moving one breaks it.",
            "clues": (
                {
                    "id": "ex-thirsty-cairn-clue-fallen-stone",
                    "wording": "One stone lies apart from the cairn on scorched sand.",
                },
            ),
        },
        "third": {
            "id": "ex-thirsty-cairn-remembers-an-unpaid-drink",
            "facts": "The cairn remembers a caravan that drank its water and poured nothing back.",
            "why": "A debt left at a well passes to whoever drinks there next.",
            "clues": (
                {
                    "id": "ex-thirsty-cairn-clue-old-tally",
                    "wording": "Scratches on the lowest stone count drinks taken and none given.",
                },
            ),
        },
        "conditions": (
            {
                "condition": {
                    "id": "ex-noon-glare",
                    "family": "hour",
                    "name": "Noon Glare",
                    "description": "The sun stands overhead and every shadow has gone.",
                },
                "note": "At noon the stones sweat, and a hand laid on one feels the cairn drink.",
            },
        ),
        "hook": None,
        "beliefs": (
            {
                "source": "clue",
                "id": "ex-thirsty-cairn-clue-upturned-cups",
                "slot": "asks",
                "wording": "Every cup at its foot is upturned, as if someone drank and poured.",
                "true": True,
            },
            {
                "source": "rumour",
                "id": "ex-thirsty-cairn-rumour-add-a-stone",
                "slot": "asks",
                "wording": "Drovers say the cairn lets you pass if you add a stone of your own.",
                "true": False,
            },
        ),
        "forward": (
            {
                "crew": {
                    "id": "ex-yusra",
                    "name": "Yusra",
                    "old_trade": "rope-maker",
                    "traits": (
                        {
                            "id": "ex-yusra-knot-wise",
                            "name": "Knot-Wise",
                            "gift": "She can tie or untie any knot, even in the dark.",
                            "cost": "She cannot leave anything crooked; she straightens what "
                            "is not hers.",
                        },
                        {
                            "id": "ex-yusra-early-riser",
                            "name": "Early Riser",
                            "gift": "She wakes before dawn every day, without fail.",
                            "cost": "After sunset she cannot see past the fire.",
                        },
                    ),
                    "history": "She made the caravan's ropes for ten crossings.",
                    "picture": {
                        "id": "crew.ex-yusra",
                        "description": "A wiry woman with coils of rope over both shoulders.",
                    },
                },
                "wounds": (),
                "scars": (),
                "weary": False,
                "spent": False,
                "stance": {"id": "offer", "name": "Offer", "description": "gives something freely"},
                "items": (
                    {
                        "id": "ex-copper-cup",
                        "name": "Copper Cup",
                        "description": "A dented copper cup passed round many fires.",
                        "picture": {
                            "id": "item.ex-copper-cup",
                            "description": "A dented copper cup on a cord.",
                        },
                    },
                ),
            },
            {
                "crew": {
                    "id": "ex-bilal",
                    "name": "Bilal",
                    "old_trade": "tinker",
                    "traits": (
                        {
                            "id": "ex-bilal-mender",
                            "name": "Mender",
                            "gift": "He can mend a pot, a strap or a split skin with what is "
                            "to hand.",
                            "cost": "He takes apart whatever he thinks he can fix.",
                        },
                        {
                            "id": "ex-bilal-dog-shy",
                            "name": "Dog-Shy",
                            "gift": "He hears a dog bark a mile off.",
                            "cost": "A barking dog sends him back the way he came.",
                        },
                    ),
                    "history": "He mended pots in the city until the road paid better.",
                    "picture": {
                        "id": "crew.ex-bilal",
                        "description": "A stooped man with a tinker's pack of pots and awls.",
                    },
                },
                "wounds": (),
                "scars": (),
                "weary": True,
                "spent": True,
                "stance": {
                    "id": "watch",
                    "name": "Watch",
                    "description": "hangs back and reads what happens",
                },
                "items": (
                    {
                        "id": "ex-water-skin",
                        "name": "Water-Skin",
                        "description": "A full goatskin of water from the last well.",
                        "picture": {
                            "id": "item.ex-water-skin",
                            "description": "A bulging goatskin stoppered with a knot of cord.",
                        },
                    },
                ),
            },
        ),
        "back_row": (
            {
                "crew": {
                    "id": "ex-samir",
                    "name": "Samir",
                    "old_trade": "camel driver",
                    "traits": (
                        {
                            "id": "ex-samir-steady",
                            "name": "Steady",
                            "gift": "Nothing hurries him.",
                            "cost": "Nothing hurries him.",
                        },
                        {
                            "id": "ex-samir-loud",
                            "name": "Loud",
                            "gift": "His call carries across a whole camp.",
                            "cost": "He cannot whisper.",
                        },
                    ),
                    "history": "He has driven camels since he could walk.",
                    "picture": {
                        "id": "crew.ex-samir",
                        "description": "A broad man leaning on a camel stick.",
                    },
                },
                "wounds": (),
                "scars": (),
                "weary": False,
                "spent": False,
            },
        ),
        "rite": None,
        "customs": (
            {
                "id": "ex-we-pay-our-water",
                "name": "We pay for our water",
                "description": "At every well the crew leave something for what they drink.",
                "picture": {
                    "id": "custom.ex-we-pay-our-water",
                    "description": "A coin and a cup side by side on a well's lip.",
                },
            },
        ),
        "notes": (),
        "pictures": (
            {
                "id": "challenge.ex-thirsty-cairn.main",
                "description": "A tall cairn of flat stones over a dry well, cups at its foot.",
                "turns": _ANY_TURN,
            },
            {
                "id": "vignette.ex-thirsty-cairn-old-tally",
                "description": "The cairn's lowest stone, scratched with rows of tally marks.",
                "turns": (3,),
            },
            {
                "id": "mood.ex-white-noon",
                "description": "A white sky over flat sand, no shadow anywhere.",
                "turns": _ANY_TURN,
            },
            {
                "id": "crew.ex-yusra",
                "description": "A wiry woman with coils of rope over both shoulders.",
                "turns": _ANY_TURN,
            },
            {
                "id": "crew.ex-bilal",
                "description": "A stooped man with a tinker's pack of pots and awls.",
                "turns": _ANY_TURN,
            },
            {
                "id": "item.ex-copper-cup",
                "description": "A dented copper cup on a cord.",
                "turns": _ANY_TURN,
            },
            {
                "id": "item.ex-water-skin",
                "description": "A bulging goatskin stoppered with a knot of cord.",
                "turns": _ANY_TURN,
            },
            {
                "id": "custom.ex-we-pay-our-water",
                "description": "A coin and a cup side by side on a well's lip.",
                "turns": _ANY_TURN,
            },
        ),
        "consequence_kinds": (
            {
                "id": "wound",
                "name": "Wound",
                "description": "A named wound card laid on a forward member.",
                "steps": 1,
                "takes": "wound-card",
            },
            {
                "id": "item-lost",
                "name": "Item lost",
                "description": "An item a forward member carried is gone.",
                "steps": 1,
                "takes": "item",
            },
        ),
        "wound_cards": (
            {
                "id": "ex-cracked-lips",
                "name": "Cracked Lips",
                "cost": "Every word hurts; they say as little as they can.",
                "scar": {
                    "id": "ex-salt-scarred-lips",
                    "name": "Salt-Scarred Lips",
                    "gift": "They can go a day without water and not complain.",
                    "cost": "They mumble, and strangers mishear them.",
                },
            },
            {
                "id": "ex-stone-chilled",
                "name": "Stone-Chilled",
                "cost": "A cold the sun cannot reach sits in their bones; they tire early.",
                "scar": {
                    "id": "ex-cool-blooded",
                    "name": "Cool-Blooded",
                    "gift": "Noon heat does not slow them.",
                    "cost": "They shiver through every night.",
                },
            },
        ),
    }
)


def _beat(
    actor: str,
    action: str,
    line: str,
    pictures: tuple[str, ...],
    *,
    target: str | None = None,
    item: str | None = None,
    lights: tuple[str, ...] = (),
    close_up: str | None = None,
) -> dict[str, object]:
    return {
        "actor": actor,
        "action": action,
        "target": target,
        "item": item,
        "lights": lights,
        "line": line,
        "pictures": pictures,
        "close_up": close_up,
    }


_MAIN = "challenge.ex-thirsty-cairn.main"

EXAMPLE_EPISODE = Episode.model_validate(
    {
        "judgement": {
            "pieces": (
                {
                    "piece": "ex-yusra",
                    "effect": "decisive",
                    "reason": "Offering, and led by the upturned cups, she drank from the cup "
                    "before she poured, which made the pour a shared drink and the cairn a host.",
                },
                {
                    "piece": "ex-copper-cup",
                    "effect": "helps",
                    "reason": "One cup for her and the cairn is what sharing a drink means.",
                },
                {
                    "piece": "ex-water-skin",
                    "effect": "helps",
                    "reason": "Bilal emptied it into the cup for the shared drink; nobody forward "
                    "carried any other water.",
                },
                {
                    "piece": "ex-bilal",
                    "effect": "hinders",
                    "reason": "Spent, he sat against the sweating stones and took their cold into "
                    "his bones.",
                },
                {
                    "piece": "ex-we-pay-our-water",
                    "effect": "helps",
                    "reason": "Their vow made the crew count the poured water as payment for what "
                    "Yusra drank, so the old debt did not pass to them.",
                },
            ),
            "spent_on_ask": ("ex-water-skin",),
            "fired_liabilities": (
                {
                    "member": "ex-bilal",
                    "source": "spent",
                    "crosses_forbids": False,
                    "reason": "Too tired to stand, he leaned on the stones; he moved none.",
                },
            ),
            "turns": (
                {
                    "outcome": "success",
                    "summary": "Bilal empties his water-skin into the copper cup; Yusra drinks "
                    "from it and pours the rest at the cairn's foot, and the cairn takes it as a "
                    "shared drink.",
                    "cause": None,
                    "consequences": (),
                },
                {
                    "outcome": "mixed",
                    "summary": "The cairn shows the last caravan's unpaid drinks. Bilal, Spent, "
                    "sits against the sweating stones, and their cold settles in his bones.",
                    "cause": None,
                    "consequences": (
                        {
                            "kind": "wound",
                            "member": "ex-bilal",
                            "card_or_item": "ex-stone-chilled",
                        },
                    ),
                },
                {
                    "outcome": "mixed",
                    "summary": "Bound by their vow, the crew name the poured water as payment for "
                    "what they drank, and the old debt passes them by. The cairn lets them pass, "
                    "but its well stays dry.",
                    "cause": None,
                    "consequences": (),
                },
            ),
            "grade": "mixed",
            "deciding": (
                "Yusra drank before she poured, so the cairn took it as a shared drink.",
                "Bilal was too spent to stay off the cold stones.",
                "The crew's vow paid for their drink, so the old debt passed them by.",
            ),
        },
        "turns": (
            {
                "title": "One Cup Between Two",
                "beats": (
                    _beat(
                        "ex-thirsty-cairn",
                        "sweats in the noon glare",
                        "The stones darken with water no rain brought.",
                        (_MAIN, "mood.ex-white-noon"),
                    ),
                    _beat(
                        "ex-bilal",
                        "empties his skin into the cup",
                        "Bilal tips his water-skin over Yusra's copper cup until the last drop is "
                        "gone.",
                        ("crew.ex-bilal", "item.ex-water-skin"),
                        target="ex-copper-cup",
                        item="ex-water-skin",
                        lights=("ex-bilal", "ex-water-skin"),
                    ),
                    _beat(
                        "ex-yusra",
                        "drinks, then pours",
                        "Yusra drinks half the cup and pours the rest where the cairn can taste "
                        "it.",
                        ("crew.ex-yusra", "item.ex-copper-cup"),
                        target="ex-thirsty-cairn",
                        item="ex-copper-cup",
                        lights=("ex-yusra", "ex-copper-cup"),
                        close_up="ex-copper-cup",
                    ),
                ),
            },
            {
                "title": "The Old Account",
                "beats": (
                    _beat(
                        "ex-thirsty-cairn",
                        "shows its tally",
                        "Scratches on the lowest stone count drinks taken and none given back.",
                        (_MAIN,),
                        target="crew",
                    ),
                    _beat(
                        "ex-bilal",
                        "sinks down against the stones",
                        "Bilal sits where the shade should be, and the stones' cold creeps into "
                        "his bones.",
                        ("crew.ex-bilal", "mood.ex-white-noon"),
                        target="ex-thirsty-cairn",
                        lights=("ex-bilal",),
                    ),
                ),
            },
            {
                "title": "Paid in Full",
                "beats": (
                    _beat(
                        "crew",
                        "keeps its vow",
                        '"We poured for what we drank," says the crew, "so the old debt is not '
                        'ours."',
                        ("custom.ex-we-pay-our-water", "vignette.ex-thirsty-cairn-old-tally"),
                        target="ex-thirsty-cairn",
                        lights=("ex-we-pay-our-water",),
                    ),
                    _beat(
                        "ex-thirsty-cairn",
                        "lets them pass",
                        "The camels rise, but the well below stays dry.",
                        (_MAIN,),
                        target="crew",
                    ),
                ),
            },
        ),
        "aftermath": {
            "epilogue": "Behind them the stones dry in the sun, one tally mark scratched through.",
            "picture": "vignette.ex-thirsty-cairn-old-tally",
            "debrief": (
                {"member": "ex-yusra", "line": "Half a cup. That is all it ever wanted."},
                {"member": "ex-bilal", "line": "I was only resting my eyes."},
            ),
        },
    }
)
