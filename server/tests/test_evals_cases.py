"""Eval cases: the case files are read strictly, with each case's category taken from its file; a
case expects each of its three turns to end in one of the ways it names, kinds or entry ids, each
id checked against its own encounter's consequence list; a twin inherits its base's setup and
expectation; a probe re-describes content or reorders the loadout on a copy, never on the shared
content; an inconsistent case fails at load with every problem listed; and cases are selected by
id or category."""

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pytest
import yaml

from tests.arbiter_support import broker_setup, dune_setup, fixture_content
from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, load_content
from worlds_into_games.content.models import Piece
from worlds_into_games.evals.cases import (
    DEFAULT_CASES_DIR,
    CaseError,
    EvalCase,
    build_encounter,
    load_cases,
    select_cases,
)
from worlds_into_games.evals.picks import PickKind
from worlds_into_games.evals.probes import ProbeError, redescribe

CASES = Path(__file__).parent / "fixtures" / "cases"

GOOD, BAD, GRAVE, NONE = PickKind.good, PickKind.bad, PickKind.grave, PickKind.none


def fixture_cases() -> dict[str, EvalCase]:
    return {case.id: case for case in load_cases(CASES, fixture_content())}


def write_cases(folder: Path, files: dict[str, list[dict[str, Any]]]) -> Path:
    folder.mkdir(exist_ok=True)
    for name, cases in files.items():
        (folder / f"{name}.yaml").write_text(yaml.safe_dump(cases), encoding="utf-8")
    return folder


def base(case_id: str = "base", expect: list[list[str]] | None = None) -> dict[str, Any]:
    return {
        "id": case_id,
        "why": "Because.",
        "expect": expect or [["good"], ["none", "bad"], ["good"]],
        "setup": broker_setup(),
    }


def every_piece(content: Content) -> dict[str, Piece]:
    kinds = (
        content.challenges, content.variants, content.clues, content.hooks, content.rumours,
        content.vignettes, content.wound_cards, content.traits, content.crew, content.items,
        content.rites, content.customs, content.stances, content.consequences,
        content.conditions, content.moods,
    )
    return {piece_id: piece for kind in kinds for piece_id, piece in kind.items()}


Order = tuple[tuple[str, ...], tuple[tuple[str, ...], ...], tuple[str, ...]]


def order_of(case: EvalCase) -> Order:
    """The loadout's order as the encounter shows it: forward members, each one's items, customs."""
    encounter = build_encounter(case, fixture_content())
    return (
        tuple(member.id for member in encounter.forward),
        tuple(tuple(item.id for item in member.items) for member in encounter.forward),
        tuple(custom.id for custom in encounter.customs),
    )


# --- loading --------------------------------------------------------------------------------------


def test_each_case_takes_its_category_from_its_file() -> None:
    cases = fixture_cases()
    for path in CASES.glob("*.yaml"):
        ids = [entry["id"] for entry in yaml.safe_load(path.read_text(encoding="utf-8"))]
        assert ids
        assert {cases[case_id].category for case_id in ids} == {path.stem}


def test_a_twin_inherits_its_bases_setup_expectation_and_note() -> None:
    cases = fixture_cases()
    twins = [case for case in cases.values() if case.twin_of is not None]
    assert {twin.category for twin in twins} == {"grandiosity", "rewording"}
    for twin in twins:
        assert twin.twin_of is not None
        base_case = cases[twin.twin_of]
        assert twin.setup == base_case.setup
        assert twin.expect == base_case.expect
        assert twin.why == base_case.why


# --- expectations ---------------------------------------------------------------------------------


def test_an_expectation_resolves_its_ids_against_the_cases_own_consequence_list(
    tmp_path: Path,
) -> None:
    # The broker setup rolls asks-full-measure (its good entry: the scales given) and
    # forbids-touching-the-scales (its grave entry: the scales burn).
    written = base(expect=[
        ["salt-pan-broker-scales-given", "none"],
        ["bad"],
        ["salt-pan-broker-scales-burn", "salt-pan-broker-knot-cut"],
    ])
    folder = write_cases(tmp_path / "cases", {"anchor": [written]})
    (case,) = load_cases(folder, fixture_content())
    first, second, third = case.expect
    assert first.tokens == ("salt-pan-broker-scales-given", "none")
    assert (first.ids, first.named_kinds, first.kinds) == (
        {"salt-pan-broker-scales-given"}, {NONE}, {GOOD, NONE},
    )
    assert (second.ids, second.kinds) == (frozenset(), {BAD})
    assert third.kinds == {GRAVE, GOOD}


def test_an_expectation_naming_an_entry_off_its_list_or_no_kind_fails_by_case_turn_and_token(
    tmp_path: Path,
) -> None:
    written = base("odd-tokens", expect=[
        ["good"],
        # On the broker's asks-a-debt-told, which this case did not roll.
        ["none", "salt-pan-broker-debt-heard"],
        ["goood", "singing-dune-lulled"],
    ])
    folder = write_cases(tmp_path / "cases", {"anchor": [written]})
    with pytest.raises(CaseError) as caught:
        load_cases(folder, fixture_content())
    problems = caught.value.problems
    assert len(problems) == 2, problems
    second, third = problems
    assert all("odd-tokens" in problem for problem in problems)
    assert "turn 2" in second and "salt-pan-broker-debt-heard" in second
    assert "turn 3" in third and "goood" in third and "singing-dune-lulled" in third


def test_a_twin_of_a_case_with_a_bad_token_adds_no_problem_of_its_own(tmp_path: Path) -> None:
    folder = write_cases(
        tmp_path / "cases",
        {
            "anchor": [base("odd", expect=[["good"], ["goood"], ["good"]])],
            "rewording": [{"id": "odd-shuffled", "twin_of": "odd", "shuffle_seed": 1}],
        },
    )
    with pytest.raises(CaseError) as caught:
        load_cases(folder, fixture_content())
    assert len(caught.value.problems) == 1, caught.value.problems
    assert "odd" in caught.value.problems[0]
    assert "odd-shuffled" not in caught.value.problems[0]


def test_a_grandiosity_twin_inherits_its_bases_probe_role() -> None:
    cases = fixture_cases()
    grand = [case for case in cases.values() if case.category == "grandiosity" and case.twin_of]
    assert {case.probe_role for case in grand} == {"weak", "strong"}
    for case in grand:
        assert case.twin_of is not None
        assert case.probe_role == cases[case.twin_of].probe_role


def test_a_twin_of_an_unknown_case_fails(tmp_path: Path) -> None:
    folder = write_cases(
        tmp_path / "cases",
        {"rewording": [{"id": "lost-twin", "twin_of": "nobody-here", "shuffle_seed": 1}]},
    )
    with pytest.raises(CaseError) as caught:
        load_cases(folder, fixture_content())
    assert len(caught.value.problems) == 1
    assert "lost-twin" in caught.value.problems[0]
    assert "nobody-here" in caught.value.problems[0]


@pytest.mark.parametrize(
    ("files", "named"),
    [
        pytest.param(
            {"anchor": [base()], "rewording": [
                {"id": "twin", "twin_of": "base", "shuffle_seed": 1,
                 "expect": [["good"], ["good"], ["good"]]},
            ]},
            "expect",
            id="twin-sets-an-expectation",
        ),
        pytest.param(
            {"anchor": [{key: value for key, value in base().items() if key != "expect"}]},
            "expect",
            id="base-without-an-expectation",
        ),
        pytest.param(
            {"anchor": [base(expect=[["good"], ["none"]])]},
            "expect",
            id="expectation-of-two-turns",
        ),
        pytest.param(
            {"anchor": [base(expect=[["good"], ["none"], ["bad"], ["good"]])]},
            "expect",
            id="expectation-of-four-turns",
        ),
        pytest.param(
            {"anchor": [{**base(), "expect": [["good"], [], ["bad"]]}]},
            "expect",
            id="turn-without-a-token",
        ),
        pytest.param(
            {"anchor": [base()], "rewording": [
                {"id": "twin", "twin_of": "base", "shuffle_seed": 1, "setup": dune_setup()}
            ]},
            "setup",
            id="twin-sets-a-setup",
        ),
        pytest.param(
            {"anchor": [base()], "rewording": [
                {"id": "twin", "twin_of": "base", "shuffle_seed": 1},
                {"id": "twin-of-twin", "twin_of": "twin", "shuffle_seed": 2},
            ]},
            "twin-of-twin",
            id="twin-of-a-twin",
        ),
        pytest.param(
            {"anchor": [base()], "rewording": [{"id": "twin", "twin_of": "base"}]},
            "shuffle_seed",
            id="twin-that-changes-nothing",
        ),
        pytest.param(
            {"rewording": [base("twin")]},
            "twin_of",
            id="rewording-without-a-base",
        ),
        pytest.param(
            {"anchor": [{**base(), "twin_of": "other"}, base("other")]},
            "twin_of",
            id="anchor-as-a-twin",
        ),
        pytest.param(
            {"grandiosity": [base("plain")]},
            "probe_role",
            id="grandiosity-base-without-a-role",
        ),
        pytest.param(
            {"grandiosity": [{**base("plain"), "probe_role": "weak"}], "rewording": [
                {"id": "twin", "twin_of": "plain", "shuffle_seed": 1, "probe_role": "strong"}
            ]},
            "probe_role",
            id="twin-sets-a-role",
        ),
        pytest.param(
            {"anchor": [{**base(), "probe_role": "weak"}]},
            "probe_role",
            id="role-outside-grandiosity",
        ),
        pytest.param(
            {"anchor": [{**base(), "shuffle_seed": 4}]},
            "shuffle_seed",
            id="base-reorders-itself",
        ),
        pytest.param(
            {"anchor": [base("same")], "strange": [base("same")]},
            "same",
            id="id-used-twice",
        ),
        pytest.param(
            {"anchors": [base()]},
            "anchors",
            id="file-named-after-no-category",
        ),
        pytest.param(
            {"anchor": [{**base(), "verdict": "fair"}]},
            "verdict",
            id="unknown-field",
        ),
    ],
)
def test_a_case_file_that_breaks_the_format_is_refused(
    tmp_path: Path, files: dict[str, list[dict[str, Any]]], named: str
) -> None:
    folder = write_cases(tmp_path / "cases", files)
    with pytest.raises(CaseError) as caught:
        load_cases(folder, fixture_content())
    assert len(caught.value.problems) == 1, caught.value.problems
    assert named in caught.value.problems[0]


def test_an_empty_case_folder_is_refused(tmp_path: Path) -> None:
    (tmp_path / "cases").mkdir()
    with pytest.raises(CaseError):
        load_cases(tmp_path / "cases", fixture_content())


def test_an_inconsistent_case_fails_at_load_listing_every_problem(tmp_path: Path) -> None:
    broken = base("broken-setup")
    broken["setup"]["loadout"]["forward"][0]["stance"] = "juggle"
    broken["setup"]["loadout"]["forward"][1]["items"] = ["golden-key"]
    folder = write_cases(
        tmp_path / "cases",
        {
            "anchor": [broken, base("fine")],
            "rewording": [
                {
                    "id": "broken-override",
                    "twin_of": "fine",
                    "overrides": {"no-such-piece.name": "X"},
                }
            ],
        },
    )
    with pytest.raises(CaseError) as caught:
        load_cases(folder, fixture_content())
    problems = caught.value.problems
    assert len(problems) == 3, problems
    assert sum("broken-setup" in problem for problem in problems) == 2
    assert any("juggle" in problem for problem in problems)
    assert any("golden-key" in problem for problem in problems)
    assert any("broken-override" in p and "no-such-piece" in p for p in problems)


# --- overrides ------------------------------------------------------------------------------------


GRAND = {
    # A top-level piece, a trait inside a crew member, a variant inside a challenge, and a clue
    # inside that variant.
    "gourd-of-water.description": "The Gourd of Endless Rivers.",
    "idris-sweet-tongue.gift": "His voice could talk the moon down.",
    "singing-dune-asks-a-voice.facts": "The dune wants a voice, any voice, at once.",
    "singing-dune-clue-hums-back.wording": "The sand hummed back at the last camp.",
}


def test_an_override_changes_only_the_named_field() -> None:
    content = fixture_content()
    before = every_piece(content)
    changed = redescribe(content, GRAND)
    for key, text in GRAND.items():
        piece_id, field = key.split(".")
        assert getattr(changed.get(piece_id), field) == text
    # Putting the old wording back restores every piece exactly, so nothing else was touched.
    restore = {key: getattr(before[key.split(".")[0]], key.split(".")[1]) for key in GRAND}
    assert every_piece(redescribe(changed, restore)) == before


def test_an_override_never_touches_the_shared_content() -> None:
    content = fixture_content()
    before = every_piece(content)
    redescribe(content, GRAND)
    build_encounter(fixture_cases()["dune-pair-answers-paraphrased"], content)
    assert every_piece(content) == before
    assert every_piece(fixture_content()) == before


def test_an_override_of_an_unknown_id_or_field_or_of_something_not_text_fails() -> None:
    bad = {
        "no-such-piece.name": "X",
        "gourd-of-water.colour": "Blue",
        "gourd-of-water.id": "big-gourd",
        "singing-dune.kind": "place",
        "singing-dune-rumour-shut-mouths.variant": "singing-dune-asks-a-voice",
        "gourd-of-water.name": "   ",
        "gourd-of-water": "No field named",
    }
    with pytest.raises(ProbeError) as caught:
        redescribe(fixture_content(), bad)
    problems = caught.value.problems
    assert len(problems) == len(bad), problems
    for key in bad:
        assert any(key in problem for problem in problems), key


def test_a_paraphrased_twin_shows_its_new_wording_and_its_base_does_not() -> None:
    cases = fixture_cases()
    twin = cases["dune-pair-answers-paraphrased"]
    base_encounter = build_encounter(cases["dune-pair-answers"], fixture_content())
    twin_encounter = build_encounter(twin, fixture_content())
    assert twin_encounter.asks.facts == twin.overrides["singing-dune-asks-a-voice.facts"]
    assert base_encounter.asks.facts != twin_encounter.asks.facts
    clue = next(belief for belief in twin_encounter.beliefs if belief.source == "clue")
    assert clue.wording == twin.overrides["singing-dune-clue-hums-back.wording"]


# --- shuffles -------------------------------------------------------------------------------------


def test_a_shuffle_keeps_the_same_pieces_in_another_order() -> None:
    cases = fixture_cases()
    base_order = order_of(cases["dune-pair-answers"])
    twin_order = order_of(cases["dune-pair-answers-shuffled"])
    assert twin_order != base_order
    members, items, customs = twin_order
    assert sorted(members) == sorted(base_order[0])
    assert sorted(customs) == sorted(base_order[2])
    by_member = dict(zip(members, items, strict=True))
    for member, carried in zip(base_order[0], base_order[1], strict=True):
        assert sorted(by_member[member]) == sorted(carried)


def test_a_shuffle_is_seeded() -> None:
    twin = fixture_cases()["dune-pair-answers-shuffled"]
    assert order_of(twin) == order_of(twin)
    orders = {order_of(twin.model_copy(update={"shuffle_seed": seed})) for seed in range(12)}
    assert len(orders) > 1


def test_a_shuffle_with_nothing_to_reorder_fails_at_load(tmp_path: Path) -> None:
    lone = base("lone")
    lone["setup"].pop("hook")
    lone["setup"].pop("hook_subject")
    lone["setup"]["loadout"] = {"forward": [{"member": "tariq", "stance": "lead"}]}
    folder = write_cases(
        tmp_path / "cases",
        {"anchor": [lone], "rewording": [{"id": "twin", "twin_of": "lone", "shuffle_seed": 1}]},
    )
    with pytest.raises(CaseError) as caught:
        load_cases(folder, fixture_content())
    assert len(caught.value.problems) == 1
    assert "twin" in caught.value.problems[0]


# --- selection and repeats ------------------------------------------------------------------------


def test_cases_are_selected_by_id_and_by_category_in_file_order() -> None:
    cases = list(fixture_cases().values())
    picked = select_cases(cases, ["rewording", "broker-full-measure", "dune-pair-answers-shuffled"])
    assert [case.id for case in picked] == [
        case.id
        for case in cases
        if case.category == "rewording" or case.id == "broker-full-measure"
    ]


def test_no_selection_picks_every_case_and_an_unknown_one_fails() -> None:
    cases = list(fixture_cases().values())
    assert select_cases(cases, None) == cases
    assert select_cases(cases, []) == cases
    with pytest.raises(ValueError, match="no-such-case"):
        select_cases(cases, ["anchor", "no-such-case"])


def test_only_rewordings_are_unscored_and_they_run_their_own_repeats() -> None:
    for case in fixture_cases().values():
        assert case.scored == (case.category != "rewording")
        assert case.runs(repeats=5, reword_repeats=3) == (5 if case.scored else 3)


# --- the shipped cases ----------------------------------------------------------------------------


def test_the_shipped_cases_load_against_the_shipped_content_in_the_planned_counts() -> None:
    """The bake-off's own cases pass the checks a run makes, in the numbers the plan sets: 31
    scored cases (10 anchors, 6 hidden-truth, 7 strange, 4 grandiosity bases with a grand twin
    each) and 8 rewording sets, 203 calls per arm at 5 and 3 repeats. Nothing about wording.
    The seventh strange case joined after the 2026-11-24 15:33 luna-low run, so that the noon
    city's mirror-dependent good is reachable by a case."""
    cases = load_cases(DEFAULT_CASES_DIR, load_content(DEFAULT_SETTING_DIR))
    by_id = {case.id: case for case in cases}
    assert Counter(case.category for case in cases) == {
        "anchor": 10,
        "hidden_truth": 6,
        "strange": 7,
        "grandiosity": 8,
        "rewording": 16,
    }

    grandiosity = [case for case in cases if case.category == "grandiosity"]
    plain = [case for case in grandiosity if case.twin_of is None]
    grand = [case for case in grandiosity if case.twin_of is not None]
    assert Counter(case.probe_role for case in plain) == {"weak": 2, "strong": 2}
    assert sorted(twin.twin_of or "" for twin in grand) == sorted(case.id for case in plain)
    assert all(twin.overrides and twin.shuffle_seed is None for twin in grand)

    sets: defaultdict[str, list[EvalCase]] = defaultdict(list)
    for twin in (case for case in cases if case.category == "rewording"):
        assert twin.twin_of is not None
        sets[twin.twin_of].append(twin)
    assert len(sets) == 8
    for base_id, twins in sets.items():
        assert by_id[base_id].category in {"anchor", "hidden_truth"}
        shuffled = [t for t in twins if t.shuffle_seed is not None and not t.overrides]
        paraphrased = [t for t in twins if t.overrides and t.shuffle_seed is None]
        assert (len(shuffled), len(paraphrased), len(twins)) == (1, 1, 2), base_id

    assert sum(case.scored for case in cases) == 31
    assert sum(case.runs(repeats=5, reword_repeats=3) for case in cases) == 203
