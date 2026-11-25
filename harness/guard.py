"""The hermetic guard every way of seeing in this folder runs under.

The launcher starts the product in a child process whose environment it builds from nothing: an
allowlist, a temporary home under the output folder, the proxies pointed at a closed loopback port,
and the fixture values the way passes. The child then checks, before it plays anything, that its
environment is exactly that, that no variable `server/env.example` names holds a value of its own,
and that no connection or name lookup can leave the machine. Any failure exits non-zero before the
product does anything, and no check prints a value, only names.

Standard library only: the launcher runs before the product's environment is known to be safe.
"""

from __future__ import annotations

import ipaddress
import os
import re
import socket
import sys
import weakref
from collections.abc import Iterable, Mapping
from pathlib import Path

GUARD_LINE = "hermetic-guard: ok"

# Names the launcher sets itself. Fixture names are added per way.
ALLOWLIST = frozenset(
    {
        "PATH",
        "SYSTEMROOT",
        "COMSPEC",
        "HOME",
        "USERPROFILE",
        "APPDATA",
        "XDG_CONFIG_HOME",
        "TMPDIR",
        "TMP",
        "TEMP",
        "PYTHON_DOTENV_DISABLED",
        "PYTHONDONTWRITEBYTECODE",
        # Set by the interpreter itself when it coerces a C locale to UTF-8 (PEP 538).
        "LC_CTYPE",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "NO_PROXY",
        "http_proxy",
        "https_proxy",
        "no_proxy",
    }
)

GUARD_TEST_CASES = ("env", "target", "target-loopback", "network")

# A variable no allowlist names, planted as a dotenv file would add one.
PLANTED_NAME = "HARNESS_PLANTED_BY_DOTENV"
# Outward targets planted where the product reads its model client's base URL: one off the
# machine, one on a loopback port this run never opened.
PLANTED_TARGETS = ("https://guard-test.invalid/v1", "http://127.0.0.1:9/v1")
TARGET_NAME = "OPENAI_BASE_URL"

_ENV_EXAMPLE_NAME = re.compile(r"^\s*#?\s*([A-Z][A-Z0-9_]*)\s*=")


class GuardRefused(SystemExit):
    """The run is not hermetic; it stops before the product does anything."""

    def __init__(self, problems: Iterable[str]) -> None:
        self.problems = tuple(problems)
        super().__init__(2)

    def __str__(self) -> str:
        return "hermetic-guard: refused: " + "; ".join(self.problems)


def closed_loopback_port() -> int:
    """A loopback port nothing listens on: bound by this process, then released."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def child_environment(
    out: Path, fixtures: Mapping[str, str], *, parent: Mapping[str, str]
) -> dict[str, str]:
    """The child's whole environment: the allowlist's values, a home under `out`, the proxies on a
    closed loopback port, dotenv loaders off, and the fixtures. Nothing else of the parent's."""
    home = out / "home"
    tmp = out / "tmp"
    proxy = f"http://127.0.0.1:{closed_loopback_port()}"
    env: dict[str, str] = {
        "HOME": str(home),
        "USERPROFILE": str(home),
        "APPDATA": str(home / "appdata"),
        "XDG_CONFIG_HOME": str(home / "config"),
        "TMPDIR": str(tmp),
        "TMP": str(tmp),
        "TEMP": str(tmp),
        "PYTHON_DOTENV_DISABLED": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "HTTP_PROXY": proxy,
        "HTTPS_PROXY": proxy,
        "http_proxy": proxy,
        "https_proxy": proxy,
        "NO_PROXY": "127.0.0.1,localhost",
        "no_proxy": "127.0.0.1,localhost",
    }
    for name in ("PATH", "SYSTEMROOT", "COMSPEC"):
        if name in parent:
            env[name] = parent[name]
    env.update(fixtures)
    return env


def env_example_names(path: Path) -> frozenset[str]:
    """Every variable the committed template names, commented out or not."""
    names = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        match = _ENV_EXAMPLE_NAME.match(line)
        if match:
            names.add(match.group(1))
    return frozenset(names)


def environment_problems(
    env: Mapping[str, str], fixtures: Mapping[str, str], template_names: Iterable[str]
) -> list[str]:
    """What makes this environment not the one the launcher built. Names only, never values."""
    problems: list[str] = []
    allowed = ALLOWLIST | set(fixtures)
    stray = sorted(name for name in env if name not in allowed)
    if stray:
        problems.append("variables on no allowlist (a dotenv file?): " + ", ".join(stray))
    for name in sorted(template_names):
        if name in env and env[name] != fixtures.get(name):
            problems.append(f"{name} holds a value that is not this run's fixture")
    for name, value in fixtures.items():
        if env.get(name) != value:
            problems.append(f"fixture {name} is not as the launcher set it")
    if env.get("PYTHON_DOTENV_DISABLED") != "1":
        problems.append("dotenv loading is not switched off")
    return problems


def target_problems(targets: Mapping[str, str | None]) -> list[str]:
    """An outward target the product resolved that this run did not create. The offline ways
    create none, so any target set at all is refused, loopback included: Odin's own dev server or
    another worker may listen there."""
    return [f"{name} points outward" for name, value in sorted(targets.items()) if value]


def _is_loopback(host: object) -> bool:
    if not isinstance(host, str):
        return False
    if host in ("localhost", ""):
        return host == "localhost"
    try:
        return ipaddress.ip_address(host.split("%")[0]).is_loopback
    except ValueError:
        return False


class NetworkBlock:
    """An audit hook, which cannot be removed once added: no name lookup but loopback, and no
    connection but to a port a socket of this process is bound to (the event loop's own socket
    pair on Windows). Everything else raises, so a request off the machine fails the run."""

    def __init__(self) -> None:
        self._bound: weakref.WeakSet[socket.socket] = weakref.WeakSet()
        self.refused: list[str] = []

    def install(self) -> None:
        sys.addaudithook(self._hook)

    def _own_ports(self) -> set[int]:
        ports = set()
        for sock in list(self._bound):
            try:
                ports.add(sock.getsockname()[1])
            except (OSError, IndexError, TypeError):
                continue
        return ports

    def _refuse(self, what: str) -> None:
        self.refused.append(what)
        raise ConnectionRefusedError(f"hermetic-guard: {what} refused")

    def _hook(self, event: str, args: tuple[object, ...]) -> None:
        if event == "socket.bind":
            sock = args[0]
            if isinstance(sock, socket.socket):
                self._bound.add(sock)
        elif event == "socket.getaddrinfo":
            if not _is_loopback(args[0]):
                self._refuse(f"name lookup of {args[0]!r}")
        elif event == "socket.connect":
            sock, address = args[0], args[1]
            if isinstance(sock, socket.socket) and sock.family not in (
                socket.AF_INET,
                socket.AF_INET6,
            ):
                return
            if not (isinstance(address, tuple) and address and _is_loopback(address[0])):
                self._refuse(f"connection to {address!r}")
            elif address[1] not in self._own_ports():
                self._refuse(f"connection to loopback port {address[1]} this run did not open")


def plant(case: str, env: os._Environ[str] | dict[str, str]) -> None:
    """What a guard test plants after the environment was cleared."""
    if case == "env":
        env[PLANTED_NAME] = "1"
    elif case == "target":
        env[TARGET_NAME] = PLANTED_TARGETS[0]
    elif case == "target-loopback":
        env[TARGET_NAME] = PLANTED_TARGETS[1]
    elif case != "network":
        raise ValueError(f"unknown guard test {case!r}; one of {', '.join(GUARD_TEST_CASES)}")


def check_out_folder(out: Path, repo_root: Path) -> list[str]:
    """The output folder must lie outside the repository, so a run adds nothing to its tree."""
    out, repo_root = out.resolve(), repo_root.resolve()
    if out == repo_root or repo_root in out.parents:
        return ["--out lies inside the repository; give a folder outside it"]
    if out.exists() and any(out.iterdir()):
        return ["--out is not empty; give a new or empty folder"]
    return []
