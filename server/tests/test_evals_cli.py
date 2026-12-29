"""The bake-off's command line (`python -m worlds_into_games.evals`): every run prints its cost
projection first; a dry run then runs on the fake model with no key and writes every result file; a
paid run refuses an unpriced model, stops after the projection without --yes, and refuses to start
when the projection passes its cap, in each case before any model is built; --projection-from takes
only real calls' output as measured; `score` rewrites a run folder's scores and summary; bad
arguments are refused with exit code 2.

No test reaches a provider: the API keys are removed from the environment for every test, and the
only model a test lets run is the dry run's fake. Every model build reads its key through
`llm.get_settings`, which the `builds` fixture watches."""

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.evals_support import GOOD, call, case, every, has_line
from worlds_into_games.content.loader import load_content
from worlds_into_games.engine import llm
from worlds_into_games.engine.cost import COST_PER_MILLION
from worlds_into_games.evals.arms import ARMS, DEFAULT_ARMS, select_arms
from worlds_into_games.evals.cases import (
    DEFAULT_REPEATS,
    DEFAULT_REWORD_REPEATS,
    load_cases,
    select_cases,
)
from worlds_into_games.evals.cli import main
from worlds_into_games.evals.cost import project_run_cost
from worlds_into_games.evals.fake_model import FAKE_MODEL_NAME
from worlds_into_games.evals.gates import GATE_NAMES, accepted_on_every_turn
from worlds_into_games.evals.grader import GRADER_EFFORT, GRADER_MODEL
from worlds_into_games.evals.grader_records import GraderRecord, disagreements_in
from worlds_into_games.evals.measured import TokenCounts, append_record, read_records
from worlds_into_games.evals.records import CallRecord
from worlds_into_games.evals.scores import RunScores
from worlds_into_games.settings import Settings

FIXTURES = Path(__file__).parent / "fixtures"
TWO_CASES = ["dune-pair-answers", "broker-full-measure"]


@pytest.fixture(autouse=True)
def no_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.fixture
def builds(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Each time a model is built: every build reads its key through `llm.get_settings`."""
    seen: list[str] = []
    real = llm.get_settings

    def watched() -> Settings:
        seen.append("build")
        return real()

    monkeypatch.setattr(llm, "get_settings", watched)
    return seen


def run_on_fixtures(*args: str) -> list[str]:
    return [
        "run",
        "--content-dir", str(FIXTURES / "content"),
        "--cases-dir", str(FIXTURES / "cases"),
        *args,
    ]


def run_dirs(out: Path) -> list[Path]:
    return sorted(path for path in out.iterdir() if path.is_dir()) if out.exists() else []


def meta_of(run_dir: Path) -> dict[str, Any]:
    return json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))


# --- a dry run ------------------------------------------------------------------------------------


def test_a_dry_run_with_the_grader_writes_every_result_file_and_needs_no_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], builds: list[str]
) -> None:
    out = tmp_path / "results"
    code = main(
        run_on_fixtures("--dry-run", "--grader", "--cases", *TWO_CASES, "--repeats", "2",
                        "--out", str(out))
    )

    assert code == 0
    (run_dir,) = run_dirs(out)
    for name in (
        "meta.json", "calls.jsonl", "scores.json", "summary.md", "grader.jsonl",
        "blind/pairs.md", "blind/key.json", "blind/ratings.csv",
    ):
        assert (run_dir / name).is_file(), name
    records = read_records(run_dir / "calls.jsonl", CallRecord)
    assert len(records) == len(DEFAULT_ARMS) * len(TWO_CASES) * 2
    assert {record.called_model for record in records} == {FAKE_MODEL_NAME}
    # The fake was handed each case's expectation, and the fixture cases' can be met.
    expect = {
        each.id: each.expect
        for each in load_cases(FIXTURES / "cases", load_content(FIXTURES / "content"))
    }
    for record in records:
        assert record.status == "ok" and record.picks is not None
        assert accepted_on_every_turn(record.picks, expect[record.case])
    scores = RunScores.model_validate_json((run_dir / "scores.json").read_text(encoding="utf-8"))
    assert [arm.arm for arm in scores.arms] == list(DEFAULT_ARMS)
    assert all(case.hit for arm in scores.arms for case in arm.cases)
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    for name in (*DEFAULT_ARMS, *GATE_NAMES.values(), *TWO_CASES):
        assert name in summary
    graded = read_records(run_dir / "grader.jsonl", GraderRecord)
    assert graded and {record.called_model for record in graded} == {FAKE_MODEL_NAME}
    assert {record.status for record in graded} == {"ok"}
    assert disagreements_in(graded) == []
    meta = meta_of(run_dir)
    assert meta["dry_run"] is True
    assert meta["projection"]
    # No model was built: the fake needs no key.
    assert builds == []
    assert str(run_dir) in capsys.readouterr().out


@pytest.mark.parametrize(
    "named",
    [
        pytest.param([",".join(TWO_CASES)], id="comma-separated"),
        pytest.param([f"{TWO_CASES[0]},", TWO_CASES[1]], id="commas-and-spaces"),
    ],
)
def test_a_rerun_takes_selected_cases_listed_with_commas_at_the_repeats_asked(
    tmp_path: Path, named: list[str]
) -> None:
    out = tmp_path / "results"
    code = main(
        run_on_fixtures("--dry-run", "--arms", "luna-low,luna-medium", "--cases", *named,
                        "--repeats", "3", "--out", str(out))
    )

    assert code == 0
    (run_dir,) = run_dirs(out)
    records = read_records(run_dir / "calls.jsonl", CallRecord)
    assert sorted({record.case for record in records}) == sorted(TWO_CASES)
    assert {record.arm for record in records} == {"luna-low", "luna-medium"}
    assert len(records) == 2 * len(TWO_CASES) * 3
    assert meta_of(run_dir)["arguments"]["cases"] == TWO_CASES


# --- a paid run, refused or stopped before any model ----------------------------------------------


def test_a_paid_run_without_yes_prints_its_projection_and_stops_before_any_model(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], builds: list[str]
) -> None:
    out = tmp_path / "results"
    assert main(run_on_fixtures("--cases", *TWO_CASES, "--out", str(out))) == 0

    assert builds == []
    assert not out.exists()
    content = load_content(FIXTURES / "content")
    cases = select_cases(load_cases(FIXTURES / "cases", content), TWO_CASES)
    projection = project_run_cost(
        select_arms(None), cases, content,
        repeats=DEFAULT_REPEATS, reword_repeats=DEFAULT_REWORD_REPEATS,
    )
    printed = capsys.readouterr().out
    for line in projection.arms:
        figures = [line.calls, line.total_usd]
        assert has_line(printed, words=[line.name, line.model], numbers=figures)
    # The projected total beside the default cap.
    assert has_line(printed, numbers=[projection.total_usd, 5.0])


UNPRICED = [
    *(pytest.param(arm.name, arm.model, [], id=f"arm-{arm.name}") for arm in ARMS.values()),
    pytest.param("luna-low", GRADER_MODEL, ["--grader"], id="grader"),
]


@pytest.mark.parametrize(("arm", "model", "extra"), UNPRICED)
def test_a_paid_run_refuses_an_unpriced_model_before_anything_else(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    builds: list[str],
    arm: str,
    model: str,
    extra: list[str],
) -> None:
    monkeypatch.delitem(COST_PER_MILLION, model, raising=False)
    out = tmp_path / "results"

    code = main(run_on_fixtures("--arms", arm, *extra, "--yes", "--out", str(out)))

    assert code == 2
    err = capsys.readouterr().err
    assert model in err and "COST_PER_MILLION" in err
    assert "Traceback" not in err
    assert builds == []
    assert not out.exists()


def test_a_paid_run_projected_past_its_cap_refuses_to_start(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], builds: list[str]
) -> None:
    out = tmp_path / "results"
    tight = run_on_fixtures("--arms", "luna-low", "--yes", "--max-usd", "0.0001", "--out", str(out))
    assert main(tight) == 2
    assert builds == []
    assert not out.exists()

    # The same run under a cap it fits goes on to build its model, and stops there for want of a
    # key, still before any folder or call.
    roomy = run_on_fixtures("--arms", "luna-low", "--yes", "--max-usd", "1000", "--out", str(out))
    assert main(roomy) == 1
    assert builds
    err = capsys.readouterr().err
    assert "OPENAI_API_KEY" in err and "Traceback" not in err
    assert not out.exists()


def test_an_unexpected_runtime_error_keeps_its_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failing(options: Any) -> int:
        raise RuntimeError("a bug, not a missing key")

    monkeypatch.setattr("worlds_into_games.evals.cli.run_command", failing)
    with pytest.raises(RuntimeError, match="a bug"):
        main(run_on_fixtures("--dry-run", "--out", str(tmp_path / "results")))


# --- projecting from an earlier run ---------------------------------------------------------------


def tokens(output: int) -> TokenCounts:
    return TokenCounts(input=4000, cache_read=0, cache_write=0, output=output, reasoning=0)


def projection_after(tmp_path: Path, source: Path, *extra: str) -> dict[str, Any]:
    out = tmp_path / "results"
    code = main(
        run_on_fixtures("--dry-run", "--arms", "luna-low", "--cases", "broker-full-measure",
                        "--repeats", "1", "--projection-from", str(source), *extra,
                        "--out", str(out))
    )
    assert code == 0
    (run_dir,) = run_dirs(out)
    projection = meta_of(run_dir)["projection"]
    assert isinstance(projection, dict)
    return projection


def graded(called_model: str, output: int) -> GraderRecord:
    return GraderRecord(
        arm="luna-low", role="candidate", case="broker-full-measure", category="anchor",
        repeat=1, model=GRADER_MODEL, called_model=called_model, effort=GRADER_EFFORT,
        status="ok", attempts=1, arbiter_kinds=every(GOOD),
        expect=(("good",), ("good",), ("good",)), expected_kinds=((GOOD,), (GOOD,), (GOOD,)),
        grader_kinds=every(GOOD), fair=True, why="Fits.", error=None, tokens=tokens(output),
        cost_usd=0.01,
    )


def test_a_projection_from_a_dry_run_keeps_the_assumptions(tmp_path: Path) -> None:
    source = tmp_path / "earlier"
    source.mkdir()
    faked = call(case("broker-full-measure"), every(GOOD), arm="luna-low").model_copy(
        update={"called_model": FAKE_MODEL_NAME, "tokens": tokens(1234)}
    )
    append_record(source / "calls.jsonl", faked)
    append_record(source / "grader.jsonl", graded(FAKE_MODEL_NAME, 777))

    projection = projection_after(tmp_path, source, "--grader")

    for line in (*projection["arms"], projection["grader"]):
        assert isinstance(line, dict)
        assert line["output_source"] == "assumed"
        assert line["output_tokens_per_call"] not in (1234, 777)


def test_a_projection_from_a_real_run_takes_its_measured_output(tmp_path: Path) -> None:
    source = tmp_path / "earlier"
    source.mkdir()
    real = call(case("broker-full-measure"), every(GOOD), arm="luna-low")
    assert real.called_model == real.model == ARMS["luna-low"].model
    append_record(source / "calls.jsonl", real.model_copy(update={"tokens": tokens(1234)}))
    append_record(source / "grader.jsonl", graded(GRADER_MODEL, 777))

    projection = projection_after(tmp_path, source, "--grader")

    (line,) = projection["arms"]
    assert (line["output_source"], line["output_tokens_per_call"]) == ("measured", 1234)
    grader = projection["grader"]
    assert isinstance(grader, dict)
    assert (grader["output_source"], grader["output_tokens_per_call"]) == ("measured", 777)


# --- the other commands ---------------------------------------------------------------------------


def test_score_rewrites_a_run_folders_scores_and_summary_and_leaves_its_ratings(
    tmp_path: Path,
) -> None:
    out = tmp_path / "results"
    code = main(
        run_on_fixtures("--dry-run", "--grader", "--cases", *TWO_CASES, "--repeats", "2",
                        "--out", str(out))
    )
    assert code == 0
    (run_dir,) = run_dirs(out)
    scores = (run_dir / "scores.json").read_text(encoding="utf-8")
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    (run_dir / "scores.json").unlink()
    (run_dir / "summary.md").write_text("stale", encoding="utf-8")
    ratings = run_dir / "blind" / "ratings.csv"
    ratings.write_text("the owner's ratings", encoding="utf-8")

    assert main(["score", str(run_dir)]) == 0

    assert (run_dir / "scores.json").read_text(encoding="utf-8") == scores
    assert (run_dir / "summary.md").read_text(encoding="utf-8") == summary
    assert ratings.read_text(encoding="utf-8") == "the owner's ratings"


# --- the full run a run projects to ---------------------------------------------------------------

ANOTHER_REWORDING = """\
- id: dune-pair-answers-reshuffled
  twin_of: dune-pair-answers
  shuffle_seed: 7
"""


def copied_cases(tmp_path: Path) -> Path:
    cases_dir = tmp_path / "cases"
    shutil.copytree(FIXTURES / "cases", cases_dir)
    return cases_dir


def add_a_rewording(cases_dir: Path) -> None:
    path = cases_dir / "rewording.yaml"
    path.write_text(path.read_text(encoding="utf-8") + ANOTHER_REWORDING, encoding="utf-8")


def one_case_run(tmp_path: Path, cases_dir: Path, label: str) -> Path:
    """A dry run of one arm on one case, at repeats below a full run's, with cases from
    `cases_dir`."""
    out = tmp_path / "results"
    code = main([
        "run", "--dry-run", "--content-dir", str(FIXTURES / "content"),
        "--cases-dir", str(cases_dir), "--arms", "luna-low", "--cases", "broker-full-measure",
        "--repeats", "1", "--reword-repeats", "1", "--label", label, "--out", str(out),
    ])  # fmt: skip
    assert code == 0
    (run_dir,) = [path for path in run_dirs(out) if path.name.endswith(label)]
    return run_dir


def test_a_run_records_the_full_run_over_every_case_so_a_new_case_raises_it(
    tmp_path: Path,
) -> None:
    cases_dir = copied_cases(tmp_path)
    before = meta_of(one_case_run(tmp_path, cases_dir, "before"))["full_run_calls_per_arm"]
    add_a_rewording(cases_dir)
    after = meta_of(one_case_run(tmp_path, cases_dir, "after"))["full_run_calls_per_arm"]
    # Neither run called the new case, and each called its one case once: the full run is every
    # case in the folder at a full run's repeats.
    assert after == before + DEFAULT_REWORD_REPEATS


def test_a_summary_projects_the_full_run_its_run_recorded_after_the_cases_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A price for the fake, so the run's calls cost something to project from.
    monkeypatch.setitem(
        COST_PER_MILLION, FAKE_MODEL_NAME,
        {"input": 100.0, "cache_read": 10.0, "cache_write": 125.0, "output": 100.0},
    )
    cases_dir = copied_cases(tmp_path)
    run_dir = one_case_run(tmp_path, cases_dir, "run")
    recorded = meta_of(run_dir)["full_run_calls_per_arm"]
    add_a_rewording(cases_dir)

    assert main(["score", str(run_dir)]) == 0

    scores = RunScores.model_validate_json((run_dir / "scores.json").read_text(encoding="utf-8"))
    (arm,) = scores.arms
    mean = arm.cost.mean_per_call_usd
    assert mean is not None and mean > 0
    assert arm.cost.full_run_usd == pytest.approx(mean * recorded)
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert has_line(summary, words=["| luna-low |"], numbers=[mean, mean * recorded])


def test_blind_score_names_a_bad_rating_plainly(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results"
    assert main(run_on_fixtures("--dry-run", "--cases", *TWO_CASES, "--repeats", "1",
                                "--out", str(out))) == 0
    (run_dir,) = run_dirs(out)
    ratings = run_dir / "blind" / "ratings.csv"
    header = ratings.read_text(encoding="utf-8").splitlines()[0]
    ratings.write_text(f"{header}\nP99,A,3,3,,\n", encoding="utf-8")

    assert main(["blind-score", str(run_dir)]) == 1
    err = capsys.readouterr().err
    assert "P99" in err and "Traceback" not in err

    ratings.write_text(f"{header}\n", encoding="utf-8")
    assert main(["blind-score", str(run_dir)]) == 0
    assert (run_dir / "blind" / "results.md").is_file()


@pytest.mark.parametrize(
    "args",
    [
        ["--repeats", "0"],
        ["--max-usd", "-1"],
        ["--arms", "luna-ultra"],
        ["--cases", "no-such-case"],
        # Values that name nothing never widen a run to its default.
        ["--cases", ","],
        ["--cases", ""],
        ["--arms", ", ,"],
    ],
    ids=["no-repeats", "negative-cap", "unknown-arm", "unknown-case", "cases-only-commas",
         "cases-empty", "arms-only-commas"],
)
def test_bad_arguments_are_refused_before_any_folder(tmp_path: Path, args: list[str]) -> None:
    out = tmp_path / "results"
    assert main(run_on_fixtures("--dry-run", *args, "--out", str(out))) == 2
    assert not out.exists()


def test_score_refuses_a_folder_that_holds_no_run(tmp_path: Path) -> None:
    assert main(["score", str(tmp_path)]) == 2


def test_help_lists_the_commands_and_returns_instead_of_exiting(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--help"]) == 0
    printed = capsys.readouterr().out
    assert all(command in printed for command in ("run", "score", "blind-score"))
    assert main(["run", "--help"]) == 0
    assert "--max-usd" in capsys.readouterr().out
