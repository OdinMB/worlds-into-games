import socket
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

import guard

FIXTURES = {"ARBITER": "static", "ENVIRONMENT": "development"}


def test_child_environment_keeps_nothing_of_the_parent_but_the_allowlist(tmp_path: Path) -> None:
    parent = {"PATH": "/usr/bin", "OPENAI_API_KEY": "sk-real", "DATABASE_URL": "postgres://x"}
    env = guard.child_environment(tmp_path, FIXTURES, parent=parent)
    assert env["PATH"] == "/usr/bin"
    assert "OPENAI_API_KEY" not in env and "DATABASE_URL" not in env
    assert env["ARBITER"] == "static"
    assert env["HOME"] == str(tmp_path / "home")
    assert env["PYTHON_DOTENV_DISABLED"] == "1"
    assert env["HTTPS_PROXY"].startswith("http://127.0.0.1:")
    assert set(env) <= guard.ALLOWLIST | set(FIXTURES)


def test_the_proxy_port_is_closed(tmp_path: Path) -> None:
    env = guard.child_environment(tmp_path, FIXTURES, parent={})
    port = int(env["HTTPS_PROXY"].rsplit(":", 1)[1])
    with socket.socket() as sock, pytest.raises(OSError):
        sock.connect(("127.0.0.1", port))


def test_a_clean_child_environment_passes(tmp_path: Path) -> None:
    env = guard.child_environment(tmp_path, FIXTURES, parent={"PATH": "/bin"})
    assert guard.environment_problems(env, FIXTURES, {"ENVIRONMENT", "OPENAI_API_KEY"}) == []


def test_a_stray_variable_is_refused_by_name_without_its_value(tmp_path: Path) -> None:
    env = guard.child_environment(tmp_path, FIXTURES, parent={})
    env["SOME_SECRET"] = "hunter2"
    problems = guard.environment_problems(env, FIXTURES, set())
    assert problems and "SOME_SECRET" in problems[0]
    assert "hunter2" not in " ".join(problems)


def test_a_template_variable_with_its_own_value_is_refused(tmp_path: Path) -> None:
    env = guard.child_environment(tmp_path, FIXTURES, parent={})
    env["ENVIRONMENT"] = "production"
    problems = guard.environment_problems(env, FIXTURES, {"ENVIRONMENT"})
    assert any("ENVIRONMENT" in problem for problem in problems)


def test_dotenv_switched_back_on_is_refused(tmp_path: Path) -> None:
    env = guard.child_environment(tmp_path, FIXTURES, parent={})
    env["PYTHON_DOTENV_DISABLED"] = "0"
    assert guard.environment_problems(env, FIXTURES, set())


def test_env_example_names_reads_commented_and_set_lines(tmp_path: Path) -> None:
    template = tmp_path / "env.example"
    template.write_text("# Optional\n# LOG_LEVEL=DEBUG\nOPENAI_API_KEY=\n# a comment = no\n")
    assert guard.env_example_names(template) == {"LOG_LEVEL", "OPENAI_API_KEY"}


def test_the_real_template_is_read() -> None:
    names = guard.env_example_names(Path(__file__).parents[2] / "server" / "env.example")
    assert "OPENAI_API_KEY" in names


@pytest.mark.parametrize("value", guard.PLANTED_TARGETS)
def test_any_outward_target_is_refused_loopback_included(value: str) -> None:
    assert guard.target_problems({"OPENAI_BASE_URL": value, "OPENAI_API_BASE": None})
    assert guard.target_problems({"OPENAI_BASE_URL": None}) == []


@pytest.mark.parametrize("case", guard.GUARD_TEST_CASES)
def test_each_planted_case_makes_the_checks_refuse(tmp_path: Path, case: str) -> None:
    if case == "network":
        return  # the network block's own test below plants the request
    env = guard.child_environment(tmp_path, FIXTURES, parent={})
    guard.plant(case, env)
    targets = {guard.TARGET_NAME: env.get(guard.TARGET_NAME)}
    assert guard.environment_problems(env, FIXTURES, set()) or guard.target_problems(targets)


def test_an_unknown_guard_test_is_an_error() -> None:
    with pytest.raises(ValueError):
        guard.plant("nothing", {})


def _in_fresh_interpreter(code: str) -> subprocess.CompletedProcess[str]:
    # The audit hook cannot be removed, so it is tried in a process of its own.
    harness = Path(guard.__file__).parent
    return subprocess.run(
        [sys.executable, "-B", "-c", textwrap.dedent(code)],
        cwd=harness,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_the_network_block_refuses_lookups_and_connections_off_the_machine() -> None:
    result = _in_fresh_interpreter(
        """
        import socket, guard
        block = guard.NetworkBlock(); block.install()
        for attempt in (
            lambda: socket.getaddrinfo("example.com", 443),
            lambda: socket.create_connection(("93.184.215.14", 443), timeout=2),
        ):
            try:
                attempt()
            except OSError:
                pass
            else:
                raise SystemExit("not refused")
        print(len(block.refused))
        """
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "2"


def test_the_network_block_refuses_a_loopback_port_the_run_did_not_open() -> None:
    result = _in_fresh_interpreter(
        """
        import socket, guard
        outsider = socket.socket(); outsider.bind(("127.0.0.1", 0)); outsider.listen()
        port = outsider.getsockname()[1]          # bound before the block: not this run's
        block = guard.NetworkBlock(); block.install()
        try:
            socket.create_connection(("127.0.0.1", port), timeout=2)
        except OSError:
            print("refused")
        """
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "refused"


def test_the_network_block_allows_a_port_this_run_opened() -> None:
    result = _in_fresh_interpreter(
        """
        import socket, guard
        block = guard.NetworkBlock(); block.install()
        own = socket.socket(); own.bind(("127.0.0.1", 0)); own.listen()
        client = socket.create_connection(own.getsockname(), timeout=2)
        client.close(); own.close()
        a, b = socket.socketpair(); a.close(); b.close()
        print("ok")
        """
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ok"


def test_out_folder_inside_the_repository_is_refused(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "x").mkdir(parents=True)
    assert guard.check_out_folder(repo / "x" / "out", repo)
    assert guard.check_out_folder(repo, repo)
    assert guard.check_out_folder(tmp_path / "elsewhere", repo) == []


def test_a_non_empty_out_folder_is_refused(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (out / "left.txt").write_text("x")
    assert guard.check_out_folder(out, tmp_path / "repo")
