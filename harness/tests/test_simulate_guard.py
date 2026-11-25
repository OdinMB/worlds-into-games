"""The simulator's negative tests, run as the real command: each planted breach must stop the run
with a non-zero exit before the guard line, and print no value it found."""

import subprocess
import sys
from pathlib import Path

import pytest

import guard

SIMULATE = Path(__file__).resolve().parents[1] / "simulate.py"


def _simulate(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(SIMULATE), *args],
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
    )


REASONS = {
    "env": f"variables on no allowlist (a dotenv file?): {guard.PLANTED_NAME}",
    "target": "OPENAI_BASE_URL points outward",
    "target-loopback": "OPENAI_BASE_URL points outward",
    "network": "refused: the planted request off the machine",
}


@pytest.mark.parametrize("case", guard.GUARD_TEST_CASES)
def test_each_guard_test_refuses_for_its_own_reason(tmp_path: Path, case: str) -> None:
    result = _simulate("--out", str(tmp_path / "out"), "--runs", "1", f"--guard-test={case}")
    assert result.returncode == 2
    assert guard.GUARD_LINE not in result.stdout
    assert REASONS[case] in result.stderr
    assert "\n" not in result.stderr.strip()  # one refusal line, nothing else refused


@pytest.mark.parametrize("judge", ["rehearsal", "haiku"])
def test_a_clean_child_passes_the_guard(tmp_path: Path, judge: str) -> None:
    result = _simulate("--out", str(tmp_path / "out"), "--runs", "1", "--judge", judge,
                       "--guard-test=env")
    assert "variables on no allowlist" in result.stderr  # the guard ran under this judge
    clean = _simulate("--out", str(tmp_path / "clean"), "--judge", judge, "--guard-only")
    assert clean.returncode == 0, clean.stderr
    assert guard.GUARD_LINE in clean.stdout.splitlines()


def test_a_whole_simulation_runs_sealed_and_leaves_only_its_output(tmp_path: Path) -> None:
    out = tmp_path / "out"
    result = _simulate("--out", str(out), "--runs", "3", "--seed", "2", "--episodes", "1")
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.splitlines()[0] == guard.GUARD_LINE
    assert (out / "report.json").is_file() and (out / "summary.md").is_file()
    assert "Violations: none" in result.stdout


def test_the_parents_secrets_never_reach_the_child(tmp_path: Path) -> None:
    # A key in the launching shell is dropped with the rest of its environment, so the child's
    # checks pass it by (the run then fails later or not at all, but never on the key).
    env = {"PATH": "/usr/bin:/bin", "OPENAI_API_KEY": "sk-from-the-shell"}
    result = _simulate("--out", str(tmp_path / "out"), "--guard-test=env", env=env)
    assert "OPENAI_API_KEY" not in result.stderr
    assert "sk-from-the-shell" not in result.stdout + result.stderr


def test_an_out_folder_inside_the_repository_is_refused() -> None:
    result = _simulate("--out", str(SIMULATE.parent / "out-in-repo"), "--runs", "1")
    assert result.returncode == 2
    assert not (SIMULATE.parent / "out-in-repo").exists()
