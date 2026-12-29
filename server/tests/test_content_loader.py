"""Loading a setting's content: the fixture loads with every piece reachable by its bare id, and
every way of breaking a setting is refused with the file and the place inside it."""

import shutil
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, get_args

import pytest
import yaml

from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, ContentError, load_content
from worlds_into_games.content.models import EFFECTS, ConsequenceEntry, Effect

FIXTURE = Path(__file__).parent / "fixtures" / "content"
BROKER = "challenges/salt-pan-broker.yaml"
DUNE = "challenges/singing-dune.yaml"
PLACES = "resting_places.yaml"
WORLD = "world.md"
GUIDANCE = "guidance.md"
WORDS = "setting.yaml"
EXAMPLE = "example.yaml"

# Parsed YAML is untyped by nature.
Yaml = Any
Change = Callable[[Path], None]


@pytest.fixture
def setting(tmp_path: Path) -> Path:
    """A writable copy of the fixture setting."""
    root = tmp_path / "setting"
    shutil.copytree(FIXTURE, root)
    return root


def in_yaml(name: str, change: Callable[[Yaml], None]) -> Change:
    def apply(root: Path) -> None:
        path = root / name
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), "utf-8")

    return apply


def put(*keys: str | int, value: object) -> Callable[[Yaml], None]:
    def change(data: Yaml) -> None:
        *parents, last = keys
        for key in parents:
            data = data[key]
        data[last] = value

    return change


def drop(*keys: str | int) -> Callable[[Yaml], None]:
    def change(data: Yaml) -> None:
        *parents, last = keys
        for key in parents:
            data = data[key]
        del data[last]

    return change


def add(*keys: str | int, value: object) -> Callable[[Yaml], None]:
    """Appends `value` to the list at `keys`."""

    def change(data: Yaml) -> None:
        for key in keys:
            data = data[key]
        data.append(value)

    return change


def grave_lost(entry_id: str) -> dict[str, str]:
    """A grave `lost` consequence entry, valid wherever a grave entry may sit."""
    return {
        "id": entry_id,
        "severity": "grave",
        "effect": "lost",
        "name": "The road keeps a walker.",
        "when": "A walker's cost crossed what is forbidden, because that is what grave answers.",
    }


# A third gift for a crew member, otherwise valid.
THIRD_TRAIT = {
    "id": "hasna-third-gift",
    "name": "Third Gift",
    "gift": "She can do one thing more.",
    "cost": "It costs her one thing more.",
}


def free_trade(action_id: str) -> dict[str, object]:
    """A resting-place action that costs nothing and gains a salt cake, valid at any place."""
    return {
        "id": action_id,
        "name": "Take a Cake of Salt",
        "description": "A cake of salt for the road.",
        "cost": 0,
        "effect": {"kind": "trade", "gains": ["salt-cake"]},
    }


def free_recon(action_id: str) -> dict[str, object]:
    """A resting-place action that costs nothing and turns a part of the next threshold up."""
    return {
        "id": action_id,
        "name": "Read the Gate",
        "description": "One part of the next threshold turns face-up.",
        "cost": 0,
        "effect": {"kind": "recon", "reveals": "part", "ahead": 1},
    }


def write(name: str, text: str) -> Change:
    def apply(root: Path) -> None:
        (root / name).write_text(text, encoding="utf-8")

    return apply


def in_text(name: str, old: str, new: str) -> Change:
    """Replaces `old`, which must be there once, by `new`."""

    def apply(root: Path) -> None:
        text = (root / name).read_text(encoding="utf-8")
        assert text.count(old) == 1
        (root / name).write_text(text.replace(old, new), encoding="utf-8")

    return apply


def delete(name: str) -> Change:
    return lambda root: (root / name).unlink()


def refusal(root: Path) -> ContentError:
    with pytest.raises(ContentError) as caught:
        load_content(root)
    return caught.value


def places(error: ContentError) -> set[tuple[str, str]]:
    return {(problem.file, problem.path) for problem in error.problems}


def ids_in(data: Yaml, *, in_picture: bool = False) -> Iterator[str]:
    """Every content id in parsed YAML: the `id` of any mapping not under a `picture` key."""
    if isinstance(data, dict):
        if "id" in data and not in_picture:
            yield data["id"]
        for key, value in data.items():
            yield from ids_in(value, in_picture=key == "picture")
    elif isinstance(data, list):
        for value in data:
            yield from ids_in(value)


def pictures_in(data: Yaml) -> Iterator[tuple[str, str]]:
    """Every (picture id, description) in parsed YAML: the mappings under a `picture` key."""
    if isinstance(data, dict):
        for key, value in data.items():
            if key == "picture":
                yield value["id"], value["description"]
            else:
                yield from pictures_in(value)
    elif isinstance(data, list):
        for value in data:
            yield from pictures_in(value)


def fixture_yaml() -> list[Yaml]:
    return [yaml.safe_load(path.read_text(encoding="utf-8")) for path in FIXTURE.rglob("*.yaml")]


# --- the fixture loads ---------------------------------------------------------------------------


def test_every_id_in_the_files_is_found_by_its_bare_id() -> None:
    content = load_content(FIXTURE)
    ids = [piece_id for data in fixture_yaml() for piece_id in ids_in(data)]
    assert len(ids) > 50
    for piece_id in ids:
        assert content.get(piece_id).id == piece_id


def test_kind_lookups_hold_the_pieces_nested_in_challenges_crew_and_wound_cards() -> None:
    content = load_content(FIXTURE)
    assert set(content.challenges) == {path.stem for path in (FIXTURE / "challenges").iterdir()}
    consequences: dict[str, ConsequenceEntry] = {}
    for challenge in content.challenges.values():
        variants = [
            variant
            for slot in (challenge.asks, challenge.forbids, challenge.third)
            for variant in slot.variants
        ]
        assert all(content.variants[variant.id] == variant for variant in variants)
        assert all(content.clues[clue.id] == clue for v in variants for clue in v.clues)
        assert all(content.hooks[hook.id] == hook for hook in challenge.hooks)
        assert all(content.rumours[rumour.id] == rumour for rumour in challenge.rumours)
        assert all(content.vignettes[vignette.id] == vignette for vignette in challenge.vignettes)
        assert all(content.wound_cards[card.id] == card for card in challenge.wound_cards)
        for entry in [*challenge.consequences, *(e for v in variants for e in v.consequences)]:
            consequences[entry.id] = entry
    assert any(variant.consequences for variant in content.variants.values())
    assert content.consequences == consequences
    crew_traits = {trait.id for member in content.crew.values() for trait in member.traits}
    scars = {card.scar.id for card in content.wound_cards.values()}
    assert set(content.traits) == crew_traits | scars
    places = yaml.safe_load((FIXTURE / PLACES).read_text(encoding="utf-8"))
    assert set(content.resting_places) == {place["id"] for place in places}
    actions = [action for place in content.resting_places.values() for action in place.actions]
    assert {action.id: action for action in actions} == content.rest_actions


def test_owner_of_names_the_piece_each_piece_sits_in() -> None:
    content = load_content(FIXTURE)
    assert content.challenges
    assert content.crew
    assert content.resting_places
    for place in content.resting_places.values():
        assert content.owner_of(place.id) is None
        assert all(content.owner_of(action.id) == place.id for action in place.actions)
    for challenge in content.challenges.values():
        variant = challenge.forbids.variants[1]
        card = challenge.wound_cards[0]
        assert content.owner_of(challenge.id) is None
        assert content.owner_of(variant.id) == challenge.id
        assert content.owner_of(variant.clues[0].id) == variant.id
        assert content.owner_of(challenge.rumours[0].id) == challenge.id
        assert content.owner_of(card.id) == challenge.id
        assert content.owner_of(card.scar.id) == card.id
        assert content.owner_of(challenge.consequences[0].id) == challenge.id
        assert content.owner_of(variant.consequences[0].id) == variant.id
    for member in content.crew.values():
        assert content.owner_of(member.id) is None
        assert content.owner_of(member.traits[-1].id) == member.id


def test_an_entry_may_name_the_ask_it_needs(setting: Path) -> None:
    in_yaml(DUNE, put("consequences", 0, "ask", value="met"))(setting)
    in_yaml(DUNE, put("consequences", 2, "ask", value="unmet-at-end"))(setting)
    content = load_content(setting)
    assert content.consequences["singing-dune-name-carried"].ask == "met"
    assert content.consequences["singing-dune-day-lost"].ask == "unmet-at-end"


def test_generic_wound_cards_are_the_wound_files_and_leave_out_the_challenges() -> None:
    content = load_content(FIXTURE)
    wounds = yaml.safe_load((FIXTURE / "wounds.yaml").read_text(encoding="utf-8"))
    challenge_cards = {
        card.id for challenge in content.challenges.values() for card in challenge.wound_cards
    }
    assert set(content.generic_wound_cards) == {card["id"] for card in wounds}
    assert challenge_cards
    assert not challenge_cards & set(content.generic_wound_cards)
    assert set(content.wound_cards) == challenge_cards | set(content.generic_wound_cards)


def test_every_picture_in_the_files_is_found_by_its_picture_id() -> None:
    content = load_content(FIXTURE)
    pictures = dict(picture for data in fixture_yaml() for picture in pictures_in(data))
    assert len(pictures) > 15
    assert {
        picture_id: picture.description for picture_id, picture in content.pictures.items()
    } == pictures


def test_an_unknown_id_is_a_key_error_naming_it() -> None:
    content = load_content(FIXTURE)
    with pytest.raises(KeyError, match="no-such-piece"):
        content.get("no-such-piece")


def test_content_hash_follows_the_files_bytes(setting: Path) -> None:
    original = load_content(FIXTURE).content_hash()
    assert load_content(setting).content_hash() == original

    stances = setting / "stances.yaml"
    before = stances.read_bytes()
    stances.write_bytes(before.replace(b"goes first", b"walks first"))
    assert stances.read_bytes() != before
    assert load_content(setting).content_hash() != original


# --- the setting's own texts ----------------------------------------------------------------------

AN_EXAMPLE = write(EXAMPLE, "encounter: {hook: null}\nepisode: {turns: []}\n")


def test_the_texts_are_read_without_their_outer_blank_lines_and_the_introduction_left_out() -> None:
    setting = load_content(FIXTURE).setting
    assert setting.world.startswith("A fixture's road")
    assert setting.world.endswith("until the fire is out.")
    guidance = setting.guidance
    assert guidance.player == "The player leads the fixture's crew."
    assert guidance.judging.splitlines() == [
        "- A door opens only to a knock.",
        "- A guest never counts the plates.",
    ]
    assert guidance.reach.startswith("What the rest")
    assert guidance.voice.startswith("Write plain lines")
    assert setting.words.company == "caravan"
    assert "knife" in setting.words.carried_things


def test_the_worked_example_is_optional(setting: Path) -> None:
    assert load_content(setting).setting.example is None
    AN_EXAMPLE(setting)
    example = load_content(setting).setting.example
    assert example is not None
    assert (example.encounter, example.episode) == ({"hook": None}, {"turns": []})


def test_files_with_windows_line_ends_give_the_same_texts(setting: Path) -> None:
    for name in (WORLD, GUIDANCE, WORDS):
        path = setting / name
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    ours, theirs = load_content(FIXTURE).setting, load_content(setting).setting
    assert (theirs.world, theirs.guidance, theirs.words) == (ours.world, ours.guidance, ours.words)


@pytest.mark.parametrize("name", [WORLD, GUIDANCE, WORDS, EXAMPLE])
def test_content_hash_follows_each_of_the_settings_texts(setting: Path, name: str) -> None:
    AN_EXAMPLE(setting)
    original = load_content(setting).content_hash()
    path = setting / name
    path.write_bytes(path.read_bytes() + b"\n")
    assert load_content(setting).content_hash() != original


def test_the_book_is_read_with_the_setting_and_stays_out_of_the_content_hash(
    setting: Path,
) -> None:
    # Rewording a button must not mark every stored run as rolled on other content.
    before = load_content(setting)
    write("book.yaml", "title: The Fixture's Road\n")(setting)
    after = load_content(setting)
    assert after.setting.book.title == "The Fixture's Road"
    assert after.setting.book != before.setting.book
    assert after.content_hash() == before.content_hash()


def test_a_setting_loads_from_inside_its_own_folder(
    setting: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(setting)
    assert load_content(Path(".")).setting.book.title == "Setting"


def test_content_with_replaced_pieces_keeps_its_setting() -> None:
    content = load_content(FIXTURE)
    stance = content.stances["lead"].model_copy(update={"description": "walks first"})
    assert content.with_replaced([stance]).setting is content.setting


def test_problems_in_the_texts_and_in_the_pieces_are_reported_together(setting: Path) -> None:
    delete(WORLD)(setting)
    in_yaml(WORDS, drop("given"))(setting)
    in_yaml("crew.yaml", put(1, "favourite_song", value="The Long Road"))(setting)
    assert places(refusal(setting)) == {
        (WORLD, ""),
        (WORDS, "given"),
        ("crew.yaml", "[1].favourite_song"),
    }


# --- a broken setting is refused ------------------------------------------------------------------

BROKEN = [
    pytest.param(
        in_yaml(BROKER, drop("forbids", "variants", 2)),
        BROKER,
        "forbids.variants",
        id="slot-with-two-variants",
    ),
    pytest.param(
        in_yaml(BROKER, drop("condition_notes", "still-air")),
        BROKER,
        "condition_notes",
        id="challenge-without-a-conditions-note",
    ),
    pytest.param(
        in_yaml(DUNE, put("condition_notes", "dust-storm", value="The dune sings into the dust.")),
        DUNE,
        "condition_notes.dust-storm",
        id="note-for-a-condition-the-setting-lacks",
    ),
    # Consequence entries: each fits its effect, grave ones sit only on forbids variants, and
    # their cards and items land.
    pytest.param(
        in_yaml(BROKER, put("consequences", 1, "severity", value="bad")),
        BROKER,
        "consequences[1]",
        id="effect-at-a-severity-it-does-not-allow",
    ),
    pytest.param(
        in_yaml(DUNE, drop("consequences", 3, "card")),
        DUNE,
        "consequences[3]",
        id="wound-without-a-card",
    ),
    pytest.param(
        in_yaml(BROKER, drop("asks", "variants", 0, "consequences", 0, "item")),
        BROKER,
        "asks.variants[0].consequences[0]",
        id="item-gained-without-an-item",
    ),
    pytest.param(
        in_yaml(BROKER, put("consequences", 3, "item", value="salt-cake")),
        BROKER,
        "consequences[3]",
        id="item-on-an-effect-that-takes-none",
    ),
    pytest.param(
        in_yaml(DUNE, drop("forbids", "variants", 1, "consequences", 0)),
        DUNE,
        "forbids",
        id="forbids-variant-without-a-grave-entry",
    ),
    pytest.param(
        in_yaml(BROKER, add("forbids", "variants", 0, "consequences", value=grave_lost("x-2"))),
        BROKER,
        "forbids",
        id="forbids-variant-with-two-grave-entries",
    ),
    pytest.param(
        in_yaml(DUNE, put("consequences", 3, "severity", value="grave")),
        DUNE,
        "consequences",
        id="grave-entry-on-the-core-list",
    ),
    pytest.param(
        in_yaml(BROKER, put("asks", "variants", 2, "consequences", value=[grave_lost("x-1")])),
        BROKER,
        "asks",
        id="grave-entry-on-an-asks-variant",
    ),
    pytest.param(
        in_yaml(BROKER, put("third", "variants", 1, "consequences", value=[grave_lost("x-1")])),
        BROKER,
        "third",
        id="grave-entry-on-a-third-variant",
    ),
    pytest.param(
        in_yaml(BROKER, put("consequences", 4, "card", value="singing-dune-sand-deaf")),
        BROKER,
        "consequences[4].card",
        id="core-entry-names-another-challenges-card",
    ),
    pytest.param(
        in_yaml(
            DUNE,
            put("forbids", "variants", 1, "consequences", 0, "card", value="salt-pan-broker-owed"),
        ),
        DUNE,
        "forbids.variants[1].consequences[0].card",
        id="variant-entry-names-another-challenges-card",
    ),
    pytest.param(
        in_yaml(BROKER, put("consequences", 4, "card", value="salt-pan-broker-settled")),
        BROKER,
        "consequences[4].card",
        id="entry-card-names-a-scar",
    ),
    pytest.param(
        in_yaml(
            BROKER, put("asks", "variants", 0, "consequences", 0, "item", value="no-such-item")
        ),
        BROKER,
        "asks.variants[0].consequences[0].item",
        id="entry-item-names-nothing",
    ),
    pytest.param(
        in_yaml(DUNE, put("consequences", 0, "ask", value="unmet-at-end")),
        DUNE,
        "consequences[0]",
        id="good-entry-as-the-price-of-an-unmet-ask",
    ),
    pytest.param(
        in_yaml(DUNE, put("consequences", 2, "ask", value="met")),
        DUNE,
        "consequences[2]",
        id="bad-entry-needing-the-ask-met",
    ),
    pytest.param(
        in_yaml(DUNE, put("forbids", "variants", 0, "consequences", 0, "ask", value="met")),
        DUNE,
        "forbids.variants[0].consequences[0]",
        id="grave-entry-needing-the-ask-met-by-the-end",
    ),
    # The game holds no table of when a line can be crossed or of what a cost needs: those are
    # the arbiter's to judge from the facts, and the bake-off's to measure (ADR-0013).
    pytest.param(
        in_yaml(
            DUNE, put("forbids", "variants", 0, "consequences", 0, "ask", value="met-this-turn")
        ),
        DUNE,
        "forbids.variants[0].consequences[0].ask",
        id="grave-entry-needing-the-ask-met-on-its-own-turn",
    ),
    pytest.param(
        in_yaml("crew.yaml", put(1, "traits", 1, "cost_needs", value=["salt-cake"])),
        "crew.yaml",
        "[1].traits[1].cost_needs",
        id="trait-naming-the-items-its-cost-needs",
    ),
    pytest.param(
        in_yaml(DUNE, put("consequences", 1, "item", value="sand-in-the-lungs")),
        DUNE,
        "consequences[1].item",
        id="entry-item-names-a-wound-card",
    ),
    pytest.param(
        in_yaml(BROKER, put("hooks", 0, "required_id", value="no-such-trait")),
        BROKER,
        "hooks[0].required_id",
        id="hook-needs-a-trait-nobody-has",
    ),
    pytest.param(
        in_yaml(BROKER, put("hooks", 1, "required_id", value="hasna-beast-speaker")),
        BROKER,
        "hooks[1].required_id",
        id="hook-needs-an-item-but-names-a-trait",
    ),
    pytest.param(
        in_yaml(DUNE, put("hooks", 0, "required_id", value="no-such-wound")),
        DUNE,
        "hooks[0].required_id",
        id="hook-needs-a-wound-card-that-does-not-exist",
    ),
    pytest.param(
        in_yaml(BROKER, put("hooks", 2, "required_id", value="hasna")),
        BROKER,
        "hooks[2]",
        id="nobody-hook-names-someone",
    ),
    pytest.param(
        in_yaml(BROKER, drop("hooks", 0, "required_id")),
        BROKER,
        "hooks[0]",
        id="trait-hook-names-no-trait",
    ),
    pytest.param(
        in_yaml(BROKER, put("rumours", 0, "variant", value="no-such-variant")),
        BROKER,
        "rumours[0].variant",
        id="rumour-points-at-nothing",
    ),
    pytest.param(
        in_yaml(BROKER, put("rumours", 0, "variant", value="singing-dune-asks-silence")),
        BROKER,
        "rumours[0].variant",
        id="rumour-points-at-another-challenges-variant",
    ),
    pytest.param(
        in_yaml(DUNE, put("vignettes", 0, "variant", value="no-such-variant")),
        DUNE,
        "vignettes[0].variant",
        id="vignette-points-at-nothing",
    ),
    pytest.param(
        in_yaml("crew.yaml", put(0, "bonds", 0, "member", value="no-such-member")),
        "crew.yaml",
        "[0].bonds[0].member",
        id="bond-points-at-nobody",
    ),
    pytest.param(
        in_yaml("crew.yaml", put(1, "grudges", 0, "member", value="no-such-member")),
        "crew.yaml",
        "[1].grudges[0].member",
        id="grudge-points-at-nobody",
    ),
    # Each crew member has exactly two gifts and brings one item of the setting's (ADR-0037).
    pytest.param(
        in_yaml("crew.yaml", drop(0, "traits", 1)),
        "crew.yaml",
        "[0].traits",
        id="member-with-one-trait",
    ),
    pytest.param(
        in_yaml("crew.yaml", add(0, "traits", value=THIRD_TRAIT)),
        "crew.yaml",
        "[0].traits",
        id="member-with-three-traits",
    ),
    pytest.param(
        in_yaml("crew.yaml", put(2, "starting_item", value="no-such-item")),
        "crew.yaml",
        "[2].starting_item",
        id="starting-item-names-nothing",
    ),
    pytest.param(
        in_yaml("crew.yaml", put(0, "starting_item", value="salt-circle")),
        "crew.yaml",
        "[0].starting_item",
        id="starting-item-names-a-rite",
    ),
    pytest.param(
        in_yaml("crew.yaml", drop(1, "starting_item")),
        "crew.yaml",
        "[1].starting_item",
        id="member-without-a-starting-item",
    ),
    pytest.param(
        in_yaml("crew.yaml", put(1, "favourite_song", value="The Long Road")),
        "crew.yaml",
        "[1].favourite_song",
        id="unknown-field",
    ),
    pytest.param(
        in_yaml(BROKER, put("asks", "variants", 0, "hint", value="Bring salt.")),
        BROKER,
        "asks.variants[0].hint",
        id="unknown-field-deep-in-a-challenge",
    ),
    pytest.param(
        in_yaml("items.yaml", put(1, "picture", "id", value="item.iron-needle")),
        "items.yaml",
        "[1].picture.id",
        id="picture-id-used-twice",
    ),
    pytest.param(
        in_yaml("crew.yaml", put(0, "picture", "id", value="item.hasna")),
        "crew.yaml",
        "[0].picture",
        id="picture-outside-its-kinds-namespace",
    ),
    pytest.param(
        in_yaml("stances.yaml", put(4, "id", value="Slip_Past")),
        "stances.yaml",
        "[4].id",
        id="id-not-kebab-case",
    ),
    pytest.param(
        in_yaml(DUNE, put("id", value="humming-dune")),
        DUNE,
        "id",
        id="challenge-file-not-named-after-its-id",
    ),
    pytest.param(write("moods.yaml", "- id: [unclosed\n"), "moods.yaml", "", id="not-yaml"),
    pytest.param(
        write("customs.yaml", "name: We pour the first water\n"),
        "customs.yaml",
        "",
        id="list-file-holding-a-mapping",
    ),
    pytest.param(delete("rites.yaml"), "rites.yaml", "", id="missing-file"),
    pytest.param(write("notes.yaml", "[]\n"), "notes.yaml", "", id="unknown-file"),
    # Resting places: 4-6 actions each, at least one of them recon, each costing 0 or 1 item, its
    # effect one of the closed kinds within its bounds, and what it gains or teaches landing.
    pytest.param(delete(PLACES), PLACES, "", id="missing-resting-places"),
    pytest.param(
        in_yaml(PLACES, drop(0, "actions", 3)), PLACES, "[0].actions", id="place-with-3-actions"
    ),
    pytest.param(
        in_yaml(
            PLACES,
            put(0, "actions", value=[free_recon("x-0"), *(free_trade(f"x-{i}") for i in range(6))]),
        ),
        PLACES,
        "[0].actions",
        id="place-with-7-actions",
    ),
    pytest.param(
        in_yaml(PLACES, put(0, "actions", 1, value=free_trade("salt-town-gate-talk"))),
        PLACES,
        "[0]",
        id="place-without-recon",
    ),
    pytest.param(
        in_yaml(PLACES, put(0, "actions", 0, "cost", value=2)),
        PLACES,
        "[0].actions[0].cost",
        id="action-costing-two-items",
    ),
    pytest.param(
        in_yaml(PLACES, put(0, "actions", 0, "effect", "kind", value="pray")),
        PLACES,
        "[0].actions[0].effect",
        id="action-of-an-unknown-kind",
    ),
    pytest.param(
        in_yaml(PLACES, put(0, "actions", 1, "effect", "ahead", value=4)),
        PLACES,
        "[0].actions[1].effect.recon.ahead",
        id="recon-four-ahead",
    ),
    pytest.param(
        in_yaml(PLACES, put(0, "actions", 0, "effect", "gains", value=["salt-cake"] * 3)),
        PLACES,
        "[0].actions[0].effect.trade.gains",
        id="trade-gaining-three-items",
    ),
    pytest.param(
        in_yaml(PLACES, put(0, "actions", 3, "effect", "teaches", value=[])),
        PLACES,
        "[0].actions[3].effect.learn.teaches",
        id="learn-teaching-nothing",
    ),
    pytest.param(
        in_yaml(PLACES, put(0, "actions", 0, "effect", "gains", 1, value="salt-circle")),
        PLACES,
        "[0].actions[0].effect.gains[1]",
        id="trade-gaining-a-rite",
    ),
    pytest.param(
        in_yaml(PLACES, put(0, "actions", 3, "effect", "teaches", 0, value="iron-needle")),
        PLACES,
        "[0].actions[3].effect.teaches[0]",
        id="learn-teaching-an-item",
    ),
    pytest.param(
        in_yaml(PLACES, put(1, "picture", "id", value="item.date-oasis")),
        PLACES,
        "[1].picture",
        id="place-picture-outside-its-namespace",
    ),
    # What a setting is beyond its pieces: its world, the guidance under four fixed headings, the
    # words of the game's own sentences and, optionally, the worked example.
    pytest.param(delete(WORLD), WORLD, "", id="missing-world"),
    pytest.param(delete(GUIDANCE), GUIDANCE, "", id="missing-guidance"),
    pytest.param(delete(WORDS), WORDS, "", id="missing-words"),
    pytest.param(write(WORLD, "\n  \n"), WORLD, "", id="empty-world"),
    pytest.param(
        in_text(
            GUIDANCE,
            "## What the crew have\n\nWhat the rest of the fixture's crew hold is out of reach.\n",
            "",
        ),
        GUIDANCE,
        "## What the crew have",
        id="guidance-heading-missing",
    ),
    pytest.param(
        in_text(GUIDANCE, "## Who the player is", "## Tone\n\nDry.\n\n## Who the player is"),
        GUIDANCE,
        "## Tone",
        id="guidance-heading-unknown",
    ),
    pytest.param(
        in_text(
            GUIDANCE,
            "## Who the player is",
            "## What the crew have\n\nLess.\n\n## Who the player is",
        ),
        GUIDANCE,
        "## What the crew have",
        id="guidance-heading-twice",
    ),
    pytest.param(
        in_text(GUIDANCE, "The player leads the fixture's crew.", ""),
        GUIDANCE,
        "## Who the player is",
        id="guidance-section-empty",
    ),
    pytest.param(
        in_text(GUIDANCE, "- A guest never", "A guest never"),
        GUIDANCE,
        "## How this world judges",
        id="judging-rule-without-its-dash",
    ),
    pytest.param(
        in_text(GUIDANCE, "Write plain lines, as", "Write plain lines,\nas"),
        GUIDANCE,
        "## How the story sounds",
        id="guidance-paragraph-on-two-lines",
    ),
    pytest.param(
        in_yaml(WORDS, put("motto", value="Salt first.")), WORDS, "motto", id="unknown-word"
    ),
    pytest.param(
        in_yaml(WORDS, put("company", value="caravan\nof salt")),
        WORDS,
        "company",
        id="word-on-two-lines",
    ),
    # A beat's words are read in lower case, a hyphenated one by its last part.
    pytest.param(
        in_yaml(WORDS, put("carried_things", 0, value="Hem-Needle")),
        WORDS,
        "carried_things[0]",
        id="carried-thing-no-beat-can-name",
    ),
    pytest.param(write(EXAMPLE, "- encounter\n"), EXAMPLE, "", id="example-that-is-a-list"),
    pytest.param(write(EXAMPLE, "encounter: {}\n"), EXAMPLE, "episode", id="example-half-there"),
    pytest.param(write("book.yaml", "motto: Go.\n"), "book.yaml", "motto", id="unknown-book-field"),
]


@pytest.mark.parametrize(("change", "file", "path"), BROKEN)
def test_a_broken_setting_is_refused_naming_the_file_and_the_place(
    setting: Path, change: Change, file: str, path: str
) -> None:
    change(setting)
    error = refusal(setting)
    assert places(error) == {(file, path)}
    assert file in str(error)


@pytest.mark.parametrize(
    ("change", "place", "first_place"),
    [
        pytest.param(
            in_yaml("items.yaml", put(0, "id", value="hasna-beast-speaker")),
            ("items.yaml", "[0].id"),
            ("crew.yaml", "[0].traits[0]"),
            id="item-and-crew-trait",
        ),
        pytest.param(
            in_yaml("stances.yaml", put(0, "id", value="singing-dune-clue-salt-crust")),
            ("stances.yaml", "[0].id"),
            (DUNE, "third.variants[0].clues[0]"),
            id="stance-and-clue",
        ),
        pytest.param(
            in_yaml(BROKER, put("rumours", 0, "id", value="rasping-voice")),
            ("wounds.yaml", "[0].scar.id"),
            (BROKER, "rumours[0]"),
            id="rumour-and-scar",
        ),
        pytest.param(
            in_yaml(BROKER, put("consequences", 0, "id", value="salt-pan-broker-clue-bright-pan")),
            (BROKER, "consequences[0].id"),
            (BROKER, "asks.variants[0].clues[0]"),
            id="core-consequence-and-clue",
        ),
        pytest.param(
            in_yaml(
                DUNE,
                put(
                    "asks", "variants", 0, "consequences", 0, "id", value="salt-pan-broker-knot-cut"
                ),
            ),
            (DUNE, "asks.variants[0].consequences[0].id"),
            (BROKER, "consequences[0]"),
            id="variant-consequence-and-another-challenges-consequence",
        ),
        pytest.param(
            in_yaml(PLACES, put(1, "actions", 2, "id", value="iron-needle")),
            (PLACES, "[1].actions[2].id"),
            ("items.yaml", "[0]"),
            id="rest-action-and-item",
        ),
    ],
)
def test_an_id_used_by_two_kinds_is_refused_naming_both_places(
    setting: Path, change: Change, place: tuple[str, str], first_place: tuple[str, str]
) -> None:
    change(setting)
    error = refusal(setting)
    assert places(error) == {place}
    assert error.problems[0].first == first_place
    assert " ".join(first_place) in str(error)


def test_shape_problems_in_several_files_are_reported_together(setting: Path) -> None:
    in_yaml("crew.yaml", put(1, "favourite_song", value="The Long Road"))(setting)
    in_yaml(DUNE, drop("asks", "variants", 0))(setting)
    error = refusal(setting)
    assert places(error) == {("crew.yaml", "[1].favourite_song"), (DUNE, "asks.variants")}
    assert "crew.yaml" in str(error)
    assert DUNE in str(error)


def test_reference_problems_of_different_rules_are_reported_together(setting: Path) -> None:
    in_yaml("items.yaml", put(0, "id", value="hasna-beast-speaker"))(setting)
    in_yaml(BROKER, put("rumours", 0, "variant", value="no-such-variant"))(setting)
    in_yaml("crew.yaml", put(0, "bonds", 0, "member", value="no-such-member"))(setting)
    error = refusal(setting)
    assert places(error) == {
        ("items.yaml", "[0].id"),
        (BROKER, "rumours[0].variant"),
        ("crew.yaml", "[0].bonds[0].member"),
    }


def test_a_condition_new_to_the_setting_needs_a_note_on_every_challenge(setting: Path) -> None:
    dust = {"id": "dust-storm", "family": "weather", "name": "Dust Storm", "description": "Brown."}
    in_yaml("conditions.yaml", add(value=dust))(setting)
    error = refusal(setting)
    assert places(error) == {(BROKER, "condition_notes"), (DUNE, "condition_notes")}


# --- consequence entries --------------------------------------------------------------------------

CORE_WOUND = (BROKER, ("consequences", 4))
FORBIDS_WOUND = (DUNE, ("forbids", "variants", 1, "consequences", 0))


@pytest.mark.parametrize(
    ("place", "card"),
    [
        pytest.param(CORE_WOUND, "owes-a-favour", id="core-entry-generic-card"),
        pytest.param(CORE_WOUND, "salt-pan-broker-salt-blind", id="core-entry-own-card"),
        pytest.param(FORBIDS_WOUND, "touched-by-the-unseen", id="variant-entry-generic-card"),
        pytest.param(FORBIDS_WOUND, "singing-dune-sand-deaf", id="variant-entry-own-card"),
    ],
)
def test_an_entry_may_name_a_generic_wound_card_or_one_of_its_challenges_own(
    setting: Path, place: tuple[str, tuple[str | int, ...]], card: str
) -> None:
    file, keys = place
    in_yaml(file, put(*keys, "card", value=card))(setting)
    content = load_content(setting)
    assert card in {entry.card for entry in content.consequences.values()}


def test_every_effect_has_a_rule() -> None:
    assert set(EFFECTS) == set(get_args(Effect))


@pytest.mark.parametrize(
    ("line", "path", "said"),
    [
        pytest.param("", "[0].name", "missing", id="left-out"),
        pytest.param("name:", "[0].name", "empty", id="nothing-after-the-colon"),
        pytest.param("name: ''", "[0].name", "empty", id="empty-quotes"),
        pytest.param("name: 1984", "[0].name", "quotes", id="a-number-for-a-text"),
        pytest.param("name: Rope\n  nme: Rope", "[0].nme", "no key", id="a-misspelt-key"),
        pytest.param("name: Rope: a long one", "", "line 2", id="a-colon-in-a-text"),
        pytest.param("name: 'Rope", "", "quote", id="a-quote-not-closed"),
        pytest.param('name: "Rope," she said', "", "quotes", id="only-a-part-in-quotes"),
        pytest.param("name: @rope", "", "@", id="a-sign-that-yaml-keeps"),
        pytest.param("name: 2031-13-01", "", "date", id="no-such-date"),
        pytest.param("name: [Rope]", "[0].name", "text", id="a-list-for-a-text"),
    ],
)
def test_a_mistake_in_a_text_is_told_for_whoever_wrote_it(
    setting: Path, line: str, path: str, said: str
) -> None:
    """Not in Pydantic's words, which speak of strings, types and extra inputs."""
    stance = f"- id: lead\n  {line}\n  description: goes first\n"
    (setting / "stances.yaml").write_text(stance, encoding="utf-8")
    problems = refusal(setting).problems
    assert [(problem.file, problem.path) for problem in problems] == [("stances.yaml", path)]
    assert said in problems[0].message


def test_a_list_left_empty_or_written_as_one_text_is_told_for_whoever_wrote_it(
    setting: Path,
) -> None:
    in_yaml("crew.yaml", put(0, "bonds", value=None))(setting)
    in_yaml("crew.yaml", put(1, "traits", value="quick"))(setting)
    said = {problem.path: problem.message for problem in refusal(setting).problems}
    assert "empty" in said["[0].bonds"]
    assert "a list" in said["[1].traits"]


# --- the shipped setting --------------------------------------------------------------------------


@pytest.mark.skipif(
    not DEFAULT_SETTING_DIR.exists(),
    reason="the shipped Salt Caravan content folder is missing",
)
def test_the_shipped_setting_loads() -> None:
    assert load_content(DEFAULT_SETTING_DIR).challenges
