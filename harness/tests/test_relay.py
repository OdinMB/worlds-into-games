import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import relay

HARNESS = Path(relay.__file__).parent


def _call(out: Path, **changes: str) -> list[str]:
    prompt = out / "tmp" / "claude-cli-x" / "system.md"
    argv = [
        "-p", "--model", "haiku", "--effort", "low", "--output-format", "json",
        "--tools", "", "--setting-sources", "", "--no-session-persistence",
        "--system-prompt-file", str(prompt), "--json-schema", "{}",
    ]
    for flag, value in changes.items():
        argv[argv.index(flag) + 1] = value
    return argv


def test_the_games_haiku_call_passes(tmp_path: Path) -> None:
    assert relay.call_problems(_call(tmp_path), tmp_path) == []


@pytest.mark.parametrize(
    ("flag", "value"),
    [("--model", "opus"), ("--tools", "Bash"), ("--setting-sources", "user"),
     ("--system-prompt-file", "/etc/passwd")],
)
def test_a_call_that_is_not_the_games_is_refused(tmp_path: Path, flag: str, value: str) -> None:
    assert relay.call_problems(_call(tmp_path, **{flag: value}), tmp_path)


def test_a_missing_or_extra_flag_is_refused(tmp_path: Path) -> None:
    call = _call(tmp_path)
    assert relay.call_problems([a for a in call if a != "--no-session-persistence"], tmp_path)
    assert relay.call_problems([*call, "--dangerously-skip-permissions"], tmp_path)
    assert relay.call_problems([*call, "--tools", "Bash"], tmp_path)


def test_the_judge_keeps_its_own_sign_in_but_no_other_service_token() -> None:
    session = {
        "PATH": "/bin", "GH_TOKEN": "g", "GITHUB_TOKEN": "g", "OPENAI_API_KEY": "o",
        "CLOUDSDK_AUTH_ACCESS_TOKEN": "c", "SOME_API_KEY": "s",
        "CLAUDE_CODE_MESSAGING_TOKEN": "m", "ANTHROPIC_BASE_URL": "u", "HTTPS_PROXY": "p",
    }
    env = relay.judge_environment(session)
    assert set(env) == {"PATH", "CLAUDE_CODE_MESSAGING_TOKEN", "ANTHROPIC_BASE_URL", "HTTPS_PROXY"}


def _fake_claude(tmp_path: Path) -> list[str]:
    script = tmp_path / "fake_claude.py"
    script.write_text(
        "import json, os, sys\n"
        "print(json.dumps({'argv': sys.argv[1:], 'stdin': sys.stdin.read(),\n"
        "                  'saw_github': 'GH_TOKEN' in os.environ, 'cwd': os.getcwd()}))\n"
    )
    return [sys.executable, str(script)]


def _client_environment() -> dict[str, str]:
    """The client's environment, as bare as the launcher's child: Windows cannot open a socket
    without SYSTEMROOT (WinError 10106), and the guard's allowlist keeps it for that reason."""
    return {name: os.environ[name] for name in ("SYSTEMROOT",) if name in os.environ}


def test_a_call_goes_through_the_relay_and_back(tmp_path: Path) -> None:
    out = tmp_path / "out"
    folder = out / "tmp" / "claude-cli-x"
    folder.mkdir(parents=True)
    with relay.Relay(out, command=_fake_claude(tmp_path), session={"GH_TOKEN": "g"}) as server:
        done = subprocess.run(
            [sys.executable, "-B", str(HARNESS / "relay_client.py"), str(server.port),
             *_call(out)],
            input="the encounter", capture_output=True, text=True, cwd=folder, timeout=60,
            env=_client_environment(),
        )
        assert done.returncode == 0, done.stderr
        reply = json.loads(done.stdout)
        assert reply["argv"] == _call(out)
        assert reply["stdin"] == "the encounter"
        assert reply["saw_github"] is False
        assert server.calls == 1


def test_a_refused_call_never_runs(tmp_path: Path) -> None:
    out = tmp_path / "out"
    folder = out / "tmp"
    folder.mkdir(parents=True)
    with relay.Relay(out, command=_fake_claude(tmp_path), session={}) as server:
        done = subprocess.run(
            [sys.executable, "-B", str(HARNESS / "relay_client.py"), str(server.port),
             *_call(out, **{"--model": "opus"})],
            input="", capture_output=True, text=True, cwd=folder, timeout=60,
            env=_client_environment(),
        )
        assert done.returncode == 2
        assert "relay refused" in done.stderr
        assert server.calls == 0 and server.refused == 1
