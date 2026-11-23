"""Eval cases: what each bake-off case sets up and expects, read strictly from the case files, and
the encounter each one gives.

A case folder holds one YAML file per category, named after it (`anchor.yaml`, `hidden_truth.yaml`,
`strange.yaml`, `grandiosity.yaml`, `rewording.yaml`), each a list of cases; a case takes its
category from its file. A base case has a setup (the fields of an `EncounterSetup`), the band of
grades it expects as `[low, high]`, and `why` that band. A twin names its base in `twin_of` and
inherits the base's setup, band, note and probe role, so it may set neither a setup nor a band: it
differs from its base only by its probe, `overrides` that re-describe content
(`<content id>.<field>: text`) and/or a `shuffle_seed` that reorders the loadout (`evals.probes`).

Twins are of two kinds. A grandiosity pair is a plain base marked `probe_role: weak` or `strong`
and its twin, the same plan re-described grandly. A rewording is always a twin, of an anchor or
hidden-truth case, shuffled or paraphrased. The scored set is every case but the rewordings.

`load_cases` refuses the whole folder with every problem listed. It assembles each case's encounter
once on the way, so an inconsistent case fails at load, never in the middle of a paid run.
"""

import hashlib
from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError

from narrative_rogue.arbiter.encounter import Encounter, assemble_encounter
from narrative_rogue.arbiter.episode import Grade
from narrative_rogue.arbiter.setup import EncounterSetup, SetupError
from narrative_rogue.content.library import Content
from narrative_rogue.content.models import Id, Text
from narrative_rogue.evals.probes import ProbeError, redescribe, shuffled

__all__ = [
    "CATEGORIES",
    "DEFAULT_CASES_DIR",
    "DEFAULT_REPEATS",
    "DEFAULT_REWORD_REPEATS",
    "CaseError",
    "Category",
    "EvalCase",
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
Band = tuple[Grade, Grade]

# A full bake-off's calls per arm on each case (`EvalCase.runs`): a scored case's repeats, and a
# rewording's. A run may ask for fewer.
DEFAULT_REPEATS = 5
DEFAULT_REWORD_REPEATS = 3


def _low_to_high(band: Band) -> Band:
    low, high = band
    if low.ordinal > high.ordinal:
        raise ValueError(f"a band runs from low to high, not {low} to {high}")
    return band


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _Entry(_Strict):
    """One case as a case file writes it, before its twin is resolved."""

    id: Id
    why: Text | None = None
    band: Annotated[Band, AfterValidator(_low_to_high)] | None = None
    setup: EncounterSetup | None = None
    twin_of: Id | None = None
    probe_role: ProbeRole | None = None
    overrides: dict[str, Text] = Field(default_factory=dict)
    shuffle_seed: int | None = None


class EvalCase(_Strict):
    """One bake-off case, its twin resolved: a twin carries its base's setup, band, note and probe
    role, plus its own overrides and shuffle seed."""

    id: str
    category: Category
    setup: EncounterSetup
    band: Band
    why: str
    twin_of: str | None = None
    probe_role: ProbeRole | None = None
    overrides: dict[str, str] = Field(default_factory=dict)
    shuffle_seed: int | None = None

    @property
    def scored(self) -> bool:
        """Whether the case counts toward the accuracy and consistency gates: every case but a
        rewording, which only checks that its base's grade holds."""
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


# --- loading --------------------------------------------------------------------------------------


# Where a case was written: its file's name, and the category the file gives it.
_Placed = tuple[str, Category, _Entry]


def load_cases(folder: Path, content: Content) -> list[EvalCase]:
    """Every case in `folder`, in file-name order and then in file order, each checked against
    `content`; `CaseError` listing every problem when any case is broken."""
    files = sorted(folder.glob("*.yaml"))
    if not files:
        raise CaseError([f"{folder}: no case files (*.yaml) here"])
    problems: list[str] = []
    placed = [entry for path in files for entry in _read(path, problems)]
    cases = _resolved(placed, problems)
    for file, case in cases:
        try:
            build_encounter(case, content)
        except (SetupError, ProbeError) as error:
            problems += [f"{file} {case.id}: {problem}" for problem in error.problems]
    if problems:
        raise CaseError(problems)
    return [case for _, case in cases]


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


def _resolved(placed: list[_Placed], problems: list[str]) -> list[tuple[str, EvalCase]]:
    """The well-formed cases with their twins resolved, each with its file; adds a problem for
    every id used twice and every case that breaks the format."""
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
        (file, _case(category, entry, by_id[entry.twin_of][1] if entry.twin_of else None))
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
    if entry.band is not None:
        yield "a twin inherits its base's band and sets none"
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
    if entry.band is None:
        yield "a base case needs a band"
    if entry.why is None:
        yield "a base case needs a why for its band"
    if entry.overrides or entry.shuffle_seed is not None:
        yield "only a twin re-describes or reorders its base (overrides, shuffle_seed)"
    if category == "grandiosity" and entry.probe_role is None:
        yield "a plain grandiosity case needs a probe_role, weak or strong"
    if category != "grandiosity" and entry.probe_role is not None:
        yield "only a plain grandiosity case has a probe_role"


def _case(category: Category, entry: _Entry, base: _Entry | None) -> EvalCase:
    """The case `entry` gives, once its format is known to hold."""
    source = base or entry
    why = entry.why or source.why
    assert source.setup is not None and source.band is not None and why is not None
    return EvalCase(
        id=entry.id,
        category=category,
        setup=source.setup,
        band=source.band,
        why=why,
        twin_of=entry.twin_of,
        probe_role=source.probe_role,
        overrides=dict(entry.overrides),
        shuffle_seed=entry.shuffle_seed,
    )


def case_files_hash(folder: Path) -> str:
    """sha256 over the case files' bytes in name order: which cases and bands a result used."""
    digest = hashlib.sha256()
    for path in sorted(folder.glob("*.yaml")):
        digest.update(path.read_bytes())
    return digest.hexdigest()


# --- encounters and selection ---------------------------------------------------------------------


def build_encounter(case: EvalCase, content: Content) -> Encounter:
    """The encounter `case` gives: its setup on its re-described copy of `content`, the loadout
    reordered when it has a shuffle seed. Raises `ProbeError` or `SetupError`."""
    probe_content = redescribe(content, case.overrides)
    setup = case.setup if case.shuffle_seed is None else shuffled(case.setup, case.shuffle_seed)
    return assemble_encounter(probe_content, setup)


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
