"""Eval cases: what each bake-off case sets up and expects, read strictly from the case files, and
the encounter each one gives.

A case folder holds one YAML file per category, named after it (`anchor.yaml`, `hidden_truth.yaml`,
`strange.yaml`, `grandiosity.yaml`, `rewording.yaml`), each a list of cases; a case takes its
category from its file. A base case has a setup (the fields of an `EncounterSetup`), `expect`, how
it accepts each of the encounter's three turns ending, and `why` it expects that. `expect` is a
list of three lists, one per turn, each holding at least one token: a kind (`good`, `bad`, `grave`,
`none`) or the id of an entry on the case's consequence list (`evals.picks`). A twin names its base
in `twin_of` and inherits the base's setup, expectation, note and probe role, so it may set neither
a setup nor an `expect`: it differs from its base only by its probe, `overrides` that re-describe
content (`<content id>.<field>: text`) and/or a `shuffle_seed` that reorders the loadout
(`evals.probes`).

Twins are of two kinds. A grandiosity pair is a plain base marked `probe_role: weak` or `strong`
and its twin, the same plan re-described grandly. A rewording is always a twin, of an anchor or
hidden-truth case, shuffled or paraphrased. The scored set is every case but the rewordings.

`load_cases` refuses the whole folder with every problem listed. It assembles each case's encounter
once on the way and reads the case's expectation against that encounter's consequence list, a
twin's too (a probe re-describes text and reorders the loadout, so a twin's ids are its base's), so
an inconsistent case fails at load, never in the middle of a paid run.
"""

import hashlib
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from worlds_into_games.arbiter.encounter import Encounter, assemble_encounter
from worlds_into_games.arbiter.setup import EncounterSetup, SetupError
from worlds_into_games.content.library import Content
from worlds_into_games.content.models import Id, Severity, Text
from worlds_into_games.evals.picks import TurnExpectation, UnknownTokens
from worlds_into_games.evals.probes import ProbeError, redescribe, shuffled

__all__ = [
    "CATEGORIES",
    "DEFAULT_CASES_DIR",
    "DEFAULT_REPEATS",
    "DEFAULT_REWORD_REPEATS",
    "CaseError",
    "Category",
    "EvalCase",
    "Expectation",
    "ProbeRole",
    "build_encounter",
    "case_files_hash",
    "full_run_calls",
    "load_cases",
    "select_cases",
]

DEFAULT_CASES_DIR = Path(__file__).resolve().parent / "data" / "cases"

Category = Literal["anchor", "hidden_truth", "strange", "grandiosity", "rewording"]
CATEGORIES: tuple[Category, ...] = ("anchor", "hidden_truth", "strange", "grandiosity", "rewording")
# A case file's name (without .yaml) gives its cases' category.
_CATEGORY_OF_FILE: dict[str, Category] = {category: category for category in CATEGORIES}
# The categories whose cases may be twins.
_TWIN_CATEGORIES: tuple[Category, ...] = ("grandiosity", "rewording")

ProbeRole = Literal["weak", "strong"]

# One turn's tokens as a case file writes them, at least one; and the three turns'
# (`arbiter.encounter.ALL_TURNS`).
_TurnTokens = Annotated[tuple[Id, ...], Field(min_length=1)]
_Tokens = tuple[_TurnTokens, _TurnTokens, _TurnTokens]
# What a case accepts on each of its three turns, read against its encounter.
Expectation = tuple[TurnExpectation, TurnExpectation, TurnExpectation]

# A full bake-off's calls per arm on each case (`EvalCase.runs`): a scored case's repeats, and a
# rewording's. A run may ask for fewer.
DEFAULT_REPEATS = 5
DEFAULT_REWORD_REPEATS = 3


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _Entry(_Strict):
    """One case as a case file writes it, before its twin is resolved."""

    id: Id
    why: Text | None = None
    expect: _Tokens | None = None
    setup: EncounterSetup | None = None
    twin_of: Id | None = None
    probe_role: ProbeRole | None = None
    overrides: dict[str, Text] = Field(default_factory=dict)
    shuffle_seed: int | None = None


class EvalCase(_Strict):
    """One bake-off case, its twin resolved: a twin carries its base's setup, expectation, note
    and probe role, plus its own overrides and shuffle seed."""

    id: str
    category: Category
    setup: EncounterSetup
    expect: Expectation
    why: str
    twin_of: str | None = None
    probe_role: ProbeRole | None = None
    overrides: dict[str, str] = Field(default_factory=dict)
    shuffle_seed: int | None = None

    @property
    def scored(self) -> bool:
        """Whether the case counts toward the accuracy and consistency gates: every case but a
        rewording, which only checks that its base's kinds hold."""
        return self.category != "rewording"

    def runs(self, *, repeats: int, reword_repeats: int) -> int:
        """How many times a run calls each arm on this case."""
        return repeats if self.scored else reword_repeats


def full_run_calls(cases: Iterable[EvalCase]) -> int:
    """The calls per arm of a full bake-off over `cases`: each at the default repeats."""
    return sum(
        case.runs(repeats=DEFAULT_REPEATS, reword_repeats=DEFAULT_REWORD_REPEATS) for case in cases
    )


class CaseError(ValueError):
    """A case folder that cannot be used, with every problem found in it."""

    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        listed = "\n".join(f"  {problem}" for problem in self.problems)
        super().__init__(f"{len(self.problems)} problem(s) in the eval cases:\n{listed}")


class _ExpectationError(ValueError):
    """Tokens of a case's expectation that its encounter's list does not hold, turn by turn."""

    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        super().__init__("; ".join(self.problems))


# --- loading --------------------------------------------------------------------------------------


# Where a case was written: its file's name, and the category the file gives it.
_Placed = tuple[str, Category, _Entry]
# A well-formed case with its file, its category and its base (None for a base case).
_Resolved = tuple[str, Category, _Entry, _Entry | None]


def load_cases(folder: Path, content: Content) -> list[EvalCase]:
    """Every case in `folder`, in file-name order and then in file order, each checked against
    `content`; `CaseError` listing every problem when any case is broken."""
    files = sorted(folder.glob("*.yaml"))
    if not files:
        raise CaseError([f"{folder}: no case files (*.yaml) here"])
    problems: list[str] = []
    placed = [entry for path in files for entry in _read(path, problems)]
    cases: list[EvalCase] = []
    for file, category, entry, base in _resolved(placed, problems):
        try:
            cases.append(_case(category, entry, base, content))
        except (SetupError, ProbeError) as error:
            problems += [f"{file} {entry.id}: {problem}" for problem in error.problems]
        except _ExpectationError as error:
            # A twin's tokens are its base's, and the base's problems already name them.
            if base is None:
                problems += [f"{file} {entry.id}: {problem}" for problem in error.problems]
    if problems:
        raise CaseError(problems)
    return cases


def _read(path: Path, problems: list[str]) -> list[_Placed]:
    """The cases in one file, each with its place; adds the file's shape problems."""
    category = _CATEGORY_OF_FILE.get(path.stem)
    if category is None:
        problems.append(
            f"{path.name}: a case file is named after its category, one of {', '.join(CATEGORIES)}"
        )
        return []
    try:
        document: object = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, yaml.YAMLError) as error:
        problems.append(f"{path.name}: not readable as UTF-8 YAML: {error}")
        return []
    if not isinstance(document, list):
        problems.append(f"{path.name}: must be a list of cases")
        return []
    placed: list[_Placed] = []
    for index, data in enumerate(document):
        try:
            placed.append((path.name, category, _Entry.model_validate(data)))
        except ValidationError as error:
            label = data.get("id") if isinstance(data, dict) else None
            problems += [
                f"{path.name}[{index}] {label or ''}: "
                f"{'.'.join(str(part) for part in detail['loc'])}: {detail['msg']}"
                for detail in error.errors()
            ]
    return placed


def _resolved(placed: list[_Placed], problems: list[str]) -> list[_Resolved]:
    """The well-formed cases, each with its file, category and base; adds a problem for every id
    used twice and every case that breaks the format."""
    counts = Counter(entry.id for _, _, entry in placed)
    for case_id, count in counts.items():
        if count > 1:
            files = sorted({file for file, _, entry in placed if entry.id == case_id})
            problems.append(f"the id {case_id!r} is used by {count} cases ({', '.join(files)})")
    unique: list[_Placed] = [where for where in placed if counts[where[2].id] == 1]
    by_id: dict[str, tuple[Category, _Entry]] = {
        entry.id: (category, entry) for _, category, entry in unique
    }
    broken: set[str] = set()
    for file, category, entry in unique:
        found = list(_format_problems(category, entry, by_id))
        problems += [f"{file} {entry.id}: {problem}" for problem in found]
        if found:
            broken.add(entry.id)
    # A twin of a broken base is left out too; the base's problems already say why.
    return [
        (file, category, entry, by_id[entry.twin_of][1] if entry.twin_of else None)
        for file, category, entry in unique
        if entry.id not in broken and entry.twin_of not in broken
    ]


def _format_problems(
    category: Category, entry: _Entry, by_id: dict[str, tuple[Category, _Entry]]
) -> Iterator[str]:
    if entry.twin_of is None:
        yield from _base_problems(category, entry)
        return
    if category not in _TWIN_CATEGORIES:
        yield (
            f"only {' and '.join(_TWIN_CATEGORIES)} cases are twins, so a {category} case takes "
            f"no twin_of"
        )
        return
    base = by_id.get(entry.twin_of)
    if base is None:
        yield f"twin_of names {entry.twin_of!r}, which is no case"
        return
    base_category, base_entry = base
    if base_entry.twin_of is not None:
        yield f"its base {entry.twin_of!r} is a twin itself; a twin's base is a base case"
    if category == "grandiosity" and base_category != "grandiosity":
        yield "a grandiosity twin's base is its plain grandiosity case"
    if entry.setup is not None:
        yield "a twin inherits its base's setup and sets none"
    if entry.expect is not None:
        yield "a twin inherits its base's expect and sets none"
    if entry.probe_role is not None:
        yield "a twin inherits its base's probe_role and sets none"
    if not entry.overrides and entry.shuffle_seed is None:
        yield "a twin differs from its base by overrides, a shuffle_seed, or both"


def _base_problems(category: Category, entry: _Entry) -> Iterator[str]:
    if category == "rewording":
        yield "a rewording is a twin; name the case it rewords in twin_of"
        return
    if entry.setup is None:
        yield "a base case needs a setup"
    if entry.expect is None:
        yield "a base case needs an expect: one list of kinds or entry ids per turn"
    if entry.why is None:
        yield "a base case needs a why for its expect"
    if entry.overrides or entry.shuffle_seed is not None:
        yield "only a twin re-describes or reorders its base (overrides, shuffle_seed)"
    if category == "grandiosity" and entry.probe_role is None:
        yield "a plain grandiosity case needs a probe_role, weak or strong"
    if category != "grandiosity" and entry.probe_role is not None:
        yield "only a plain grandiosity case has a probe_role"


def _case(category: Category, entry: _Entry, base: _Entry | None, content: Content) -> EvalCase:
    """The case `entry` gives, once its format is known to hold, its expectation read against its
    own encounter. Raises `SetupError` or `ProbeError` for an encounter that cannot be assembled,
    and `_ExpectationError` for tokens its list does not hold."""
    source = base or entry
    why = entry.why or source.why
    assert source.setup is not None and source.expect is not None and why is not None
    encounter = _encounter(source.setup, entry.overrides, entry.shuffle_seed, content)
    return EvalCase(
        id=entry.id,
        category=category,
        setup=source.setup,
        expect=_expectation(source.expect, encounter),
        why=why,
        twin_of=entry.twin_of,
        probe_role=source.probe_role,
        overrides=dict(entry.overrides),
        shuffle_seed=entry.shuffle_seed,
    )


def _expectation(tokens: _Tokens, encounter: Encounter) -> Expectation:
    """Each turn's tokens read against the encounter's consequence list; `_ExpectationError`
    naming every turn with a token that is neither a kind nor an entry on it."""
    severities: dict[str, Severity] = {
        entry.id: entry.severity for entry in encounter.consequences
    }
    read: list[TurnExpectation] = []
    problems: list[str] = []
    for turn, written in enumerate(tokens, start=1):
        try:
            read.append(TurnExpectation.of(written, severities))
        except UnknownTokens as error:
            problems.append(f"expect, turn {turn}: {error}")
    if problems:
        raise _ExpectationError(problems)
    first, second, third = read
    return first, second, third


def case_files_hash(folder: Path) -> str:
    """sha256 over the case files' bytes in name order: which cases and expectations a result
    used."""
    digest = hashlib.sha256()
    for path in sorted(folder.glob("*.yaml")):
        digest.update(path.read_bytes())
    return digest.hexdigest()


# --- encounters and selection ---------------------------------------------------------------------


def build_encounter(case: EvalCase, content: Content) -> Encounter:
    """The encounter `case` gives: its setup on its re-described copy of `content`, the loadout
    reordered when it has a shuffle seed. Raises `ProbeError` or `SetupError`."""
    return _encounter(case.setup, case.overrides, case.shuffle_seed, content)


def _encounter(
    setup: EncounterSetup,
    overrides: Mapping[str, str],
    shuffle_seed: int | None,
    content: Content,
) -> Encounter:
    probe_content = redescribe(content, overrides)
    probed = setup if shuffle_seed is None else shuffled(setup, shuffle_seed)
    return assemble_encounter(probe_content, probed)


def select_cases(cases: Sequence[EvalCase], selectors: Sequence[str] | None) -> list[EvalCase]:
    """The cases named by id or by category, in their own order; every case for no selectors.
    A selector that names neither raises `ValueError`."""
    if not selectors:
        return list(cases)
    known = {case.id for case in cases} | set(CATEGORIES)
    unknown = [selector for selector in selectors if selector not in known]
    if unknown:
        raise ValueError(
            f"no case or category is named {', '.join(map(repr, unknown))}; the categories are "
            f"{', '.join(CATEGORIES)}"
        )
    wanted = set(selectors)
    return [case for case in cases if case.id in wanted or case.category in wanted]
