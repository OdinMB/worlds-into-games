"""The worked example the arbiter's system prompt shows: an example-only encounter and a legal
episode for it.

The encounter is built as the real model and rendered by `render_encounter`, so the example's
input reads exactly like a real user message. Its challenge, consequence entries, crew, items,
custom, condition, wound card and pictures exist only here (`ex-` ids). Its stances are copies
of the shipped content's (`stances.yaml`), held equal to it by `test_arbiter_prompt.py`, so a
content edit fails a test until the copy here follows it. That test file also checks that the
episode, as the prompt shows it, parses and passes `enforce` against this encounter without a
correction.

The consequence list holds one entry of each shape the arbiter must weigh: a core good and a core
bad entry the scene does not earn, a core bad wound, a good entry on the rolled asks, and a grave
`lost` on the rolled forbids that no fired cost crosses. The episode shows, once each: every
forward member acting in turn 1; the ask met in turn 1 by a committed piece that a true clue led
there, with water a forward member carries, and met in every turn after; that water-skin spent on
the ask, so it leaves the loadout without being a bad consequence; the asks variant's good entry
picked on the turn the ask is met, on the caravan, its target null, and told in its turn's story
as the cairn gives its guests a gift; a decisive piece lit where it acts and shown in close-up; a
trait's cost judged to show in the turn the scene touches it, without crossing the forbids, while
the traits this scene does not touch stay quiet; the bad wound picked on the turn the member whose
cost earned it lies against the stones; a turn that ends with none, the crew
acting through a custom, its story telling no entry's outcome; a reveal vignette in turn 3; and a
false rumour no committed piece can act on (nobody forward carries a stone of their own). Keep it
true to the prompt's rules: it is the one whole episode the model sees.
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
            "stakes": "Pass the cairn today, or go round by the dunes.",
            "consequences": (
                {
                    "id": "ex-thirsty-cairn-well-fills",
                    "severity": "good",
                    "effect": "item-gained",
                    "name": "The dry well fills, and the crew carry away a gourd of its sweet "
                    "water.",
                    "when": (
                        "The crew poured out more water than they drank, because the well "
                        "gives back twice what it is given."
                    ),
                    "item": "ex-sweet-water-gourd",
                },
                {
                    "id": "ex-thirsty-cairn-round-by-the-dunes",
                    "severity": "bad",
                    "effect": "item-lost",
                    "name": "The crew go round by the dunes, and the sand swallows something "
                    "a walker carried.",
                    "when": (
                        "The cairn was not made a host, because a cairn that is no host lets "
                        "nobody pass."
                    ),
                },
                {
                    "id": "ex-thirsty-cairn-cold-in-the-bones",
                    "severity": "bad",
                    "effect": "wound",
                    "name": "The cairn's cold settles in a walker's bones.",
                    "when": (
                        "A walker fell or lay against the sweating stones, because the cairn "
                        "drinks the warmth of whoever lies on it."
                    ),
                    "card": "ex-stone-chilled",
                },
            ),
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
            "consequences": (
                {
                    "id": "ex-thirsty-cairn-guest-gift",
                    "severity": "good",
                    "effect": "item-gained",
                    "name": "The cairn, made a host, gives its guests a token left between its "
                    "stones by an earlier guest.",
                    "when": (
                        "Someone poured at its foot and drank from the same cup, because a host "
                        "gives its guests a gift."
                    ),
                    "item": "ex-travellers-token",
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
            "consequences": (
                {
                    "id": "ex-thirsty-cairn-stone-kept",
                    "severity": "grave",
                    "effect": "lost",
                    "name": "The cairn keeps the walker who moved its stone, in the stone's "
                    "place.",
                    "when": (
                        "A walker's cost made them move a stone of the cairn, because a broken "
                        "promise is paid for by the one who broke it."
                    ),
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
                    "starting_item": "ex-copper-cup",
                    "history": "She made the caravan's ropes for ten crossings.",
                    "picture": {
                        "id": "crew.ex-yusra",
                        "description": "A wiry woman with coils of rope over both shoulders.",
                    },
                },
                "wounds": (),
                "scars": (),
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
                    "starting_item": "ex-water-skin",
                    "history": "He mended pots in the city until the road paid better.",
                    "picture": {
                        "id": "crew.ex-bilal",
                        "description": "A stooped man with a tinker's pack of pots and awls.",
                    },
                },
                "wounds": (),
                "scars": (),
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
                    # He carries nothing here; a crew member still names the item they brought.
                    "starting_item": "ex-copper-cup",
                    "history": "He has driven camels since he could walk.",
                    "picture": {
                        "id": "crew.ex-samir",
                        "description": "A broad man leaning on a camel stick.",
                    },
                },
                "wounds": (),
                "scars": (),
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
        "wound_cards": (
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
        "spoils": (
            {
                "id": "ex-sweet-water-gourd",
                "name": "Gourd of Sweet Water",
                "description": "A gourd filled at the cairn's well, cool even at noon.",
                "picture": {
                    "id": "item.ex-sweet-water-gourd",
                    "description": "A round gourd beaded with cold water, its neck tied with cord.",
                },
            },
            {
                "id": "ex-travellers-token",
                "name": "Traveller's Token",
                "description": "A worn bronze token an earlier guest left between the stones.",
                "picture": {
                    "id": "item.ex-travellers-token",
                    "description": "A worn bronze disc pierced for a cord, green at its edges.",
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
                    "reason": "Sure he could mend the upturned cups, he lay against the sweating "
                    "stones to take them apart, and took their cold into his bones.",
                },
                {
                    "piece": "ex-we-pay-our-water",
                    "effect": "helps",
                    "reason": "Their vow made the crew count the poured water as payment for what "
                    "Yusra drank, so the old debt did not pass to them.",
                },
            ),
            "spent_on_ask": ("ex-water-skin",),
            "turns": (
                {
                    "summary": "Bilal empties his water-skin into the copper cup; Yusra drinks "
                    "from it and pours the rest at the cairn's foot. The cairn takes it as a "
                    "shared drink and, made a host, gives its guests a token from between its "
                    "stones.",
                    "acted": ("ex-bilal", "ex-water-skin", "ex-yusra", "ex-copper-cup"),
                    "fired": (),
                    "ask": "met",
                    "consequence": "ex-thirsty-cairn-guest-gift",
                    "target": None,
                    "reason": "Yusra drank from the cup she poured from, so the cairn is a host, "
                    "and a host gives its guests a gift.",
                },
                {
                    "summary": "The cairn shows the last caravan's unpaid drinks. Bilal, sure he "
                    "can mend the upturned cups at its foot, lies against the sweating stones to "
                    "take them apart, and their cold settles in his bones.",
                    "acted": ("ex-bilal",),
                    "fired": (
                        {
                            "member": "ex-bilal",
                            "source": "ex-bilal-mender",
                            "crosses_forbids": False,
                            "reason": "He takes apart the cups he thinks he can fix, lying "
                            "against the stones to reach them; he moves no stone.",
                        },
                    ),
                    "ask": "met",
                    "consequence": "ex-thirsty-cairn-cold-in-the-bones",
                    "target": "ex-bilal",
                    "reason": "He lay against the sweating stones, and the cairn drinks the "
                    "warmth of whoever lies on it.",
                },
                {
                    "summary": "Bound by their vow, the crew name the poured water as payment for "
                    "what they drank, and the old debt passes them by. The cairn lets them pass, "
                    "but its well stays dry.",
                    "acted": ("ex-we-pay-our-water",),
                    "fired": (),
                    "ask": "met",
                    "consequence": None,
                    "target": None,
                    "reason": "Settling the old debt is no gain on the list, and the crew poured "
                    "no more than they drank, so the well does not fill.",
                },
            ),
            "deciding": (
                "Yusra drank before she poured, so the cairn took it as a shared drink.",
                "Bilal lay against the cold stones to take apart cups he thought he could mend.",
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
                    _beat(
                        "ex-thirsty-cairn",
                        "gives a guest-gift",
                        "The stones drink, and a worn bronze token slides from between them into "
                        "Yusra's palm.",
                        (_MAIN,),
                        target="crew",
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
                        "takes apart the cups at the cairn's foot",
                        "Sure he can mend them, Bilal lies against the stones to prise the "
                        "upturned cups apart, and their cold creeps into his bones.",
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
                        "The camels rise, and the crew walk on past the cairn.",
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
                {"member": "ex-bilal", "line": "Every one of those cups wanted mending."},
            ),
        },
    }
)
