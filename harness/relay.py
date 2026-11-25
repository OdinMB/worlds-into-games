"""The Haiku judge's way out of the seal.

The game runs sealed (`guard.py`): no session variables, no network. The Haiku judge is the
Claude Code CLI, which needs this cloud session's (or this machine's) own sign-in. So the
launcher, which keeps the session's environment, listens on a loopback port it picks itself, and
the sealed game's CLI command is `relay_client.py`, which hands the call over that port. The
launcher checks the call is the headless, tool-less `claude -p` the game's Haiku mode makes,
runs the real CLI with the session's environment minus every token the judge has no use for,
and hands back what it printed.

Standard library only, like the guard.
"""

from __future__ import annotations

import base64
import json
import socket
import socketserver
import struct
import subprocess
import threading
from collections.abc import Mapping, Sequence
from pathlib import Path

# The flags the game's Haiku mode always passes (engine/claude_cli.py): headless, no tools, no
# settings files, no saved session. A call without any of them is refused.
REQUIRED_FLAGS: tuple[tuple[str, ...], ...] = (
    ("-p",),
    ("--tools", ""),
    ("--setting-sources", ""),
    ("--no-session-persistence",),
    ("--output-format", "json"),
)
# Only these may follow, each with one value.
VALUED_FLAGS = frozenset({"--model", "--effort", "--system-prompt-file", "--json-schema"})
ALLOWED_MODELS = frozenset({"haiku"})

# Session variables the judge never needs: credentials for other services.
_WITHHELD_SUFFIXES = ("_TOKEN", "_API_KEY", "_SECRET", "_PASSWORD")
_WITHHELD = frozenset({"GH_TOKEN", "GITHUB_TOKEN", "CLOUDSDK_AUTH_ACCESS_TOKEN", "OPENAI_API_KEY"})
# ...except the ones the CLI signs in or reaches its own gateway with.
_KEPT_FOR_CLAUDE = ("CLAUDE", "ANTHROPIC", "CCR_")

MAX_MESSAGE = 16 * 1024 * 1024


def judge_environment(session: Mapping[str, str]) -> dict[str, str]:
    """The session's environment as the real CLI gets it: credentials for other services out."""
    env = {}
    for name, value in session.items():
        upper = name.upper()
        kept = upper.startswith(_KEPT_FOR_CLAUDE)
        if not kept and (upper in _WITHHELD or upper.endswith(_WITHHELD_SUFFIXES)):
            continue
        env[name] = value
    return env


def call_problems(argv: Sequence[str], out: Path) -> list[str]:
    """Why `argv` is not the game's Haiku call. The system prompt must be a file the sealed run
    wrote under its output folder."""
    problems = []
    for flag in REQUIRED_FLAGS:
        if not any(tuple(argv[i : i + len(flag)]) == flag for i in range(len(argv))):
            problems.append(f"missing {' '.join(flag) or flag[0]}")
    allowed_bare = {flag[0] for flag in REQUIRED_FLAGS}
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg in VALUED_FLAGS:
            if index + 1 >= len(argv):
                problems.append(f"{arg} without a value")
                break
            value = argv[index + 1]
            if arg == "--model" and value not in ALLOWED_MODELS:
                problems.append(f"model {value!r} is not the Haiku judge")
            if arg == "--system-prompt-file":
                path = Path(value).resolve()
                if out.resolve() not in path.parents:
                    problems.append("the system prompt is not under the run's output folder")
            index += 2
        elif arg in allowed_bare:
            required = next(flag for flag in REQUIRED_FLAGS if flag[0] == arg)
            if tuple(argv[index : index + len(required)]) != required:
                problems.append(f"{arg} with another value than {required[1:]!r}")
            index += len(required)
        else:
            problems.append(f"unexpected argument {arg!r}")
            index += 1
    return problems


def _send(sock: socket.socket, message: dict[str, object]) -> None:
    data = json.dumps(message).encode()
    sock.sendall(struct.pack(">I", len(data)) + data)


def _receive(sock: socket.socket) -> dict[str, object]:
    def exactly(count: int) -> bytes:
        chunks = b""
        while len(chunks) < count:
            chunk = sock.recv(count - len(chunks))
            if not chunk:
                raise ConnectionError("the relay closed mid-message")
            chunks += chunk
        return chunks

    (length,) = struct.unpack(">I", exactly(4))
    if length > MAX_MESSAGE:
        raise ConnectionError("relay message too large")
    return json.loads(exactly(length))


def ask(port: int, argv: Sequence[str], stdin: bytes, cwd: str) -> dict[str, object]:
    """The sealed side: one call over the relay; the reply's returncode, stdout and stderr."""
    with socket.create_connection(("127.0.0.1", port), timeout=600) as sock:
        _send(sock, {"argv": list(argv), "stdin": base64.b64encode(stdin).decode(), "cwd": cwd})
        return _receive(sock)


class Relay:
    """The launcher's side: a loopback server on a port it picks, one call at a time."""

    def __init__(
        self,
        out: Path,
        *,
        command: Sequence[str] = ("claude",),
        session: Mapping[str, str],
        timeout_s: float = 300.0,
    ) -> None:
        self.out = out
        self.command = tuple(command)
        self.env = judge_environment(session)
        self.timeout_s = timeout_s
        self.calls = 0
        self.refused = 0
        relay = self

        class Handler(socketserver.BaseRequestHandler):
            def handle(self) -> None:
                relay._handle(self.request)

        self._server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def port(self) -> int:
        return self._server.server_address[1]

    def __enter__(self) -> Relay:
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._server.shutdown()
        self._server.server_close()

    def _handle(self, sock: socket.socket) -> None:
        try:
            request = _receive(sock)
            argv = [str(a) for a in request["argv"]]  # type: ignore[union-attr]
            problems = call_problems(argv, self.out)
            cwd = Path(str(request["cwd"])).resolve()
            if self.out.resolve() not in cwd.parents:
                problems.append("the call's folder is not under the run's output folder")
            if problems:
                self.refused += 1
                _send(sock, {"returncode": 2, "stdout": "", "stderr": base64.b64encode(
                    ("relay refused: " + "; ".join(problems)).encode()).decode()})
                return
            self.calls += 1
            try:
                done = subprocess.run(
                    [*self.command, *argv],
                    input=base64.b64decode(str(request["stdin"])),
                    capture_output=True,
                    cwd=cwd,
                    env=self.env,
                    timeout=self.timeout_s,
                    check=False,
                )
                reply = {"returncode": done.returncode, "stdout": done.stdout,
                         "stderr": done.stderr}
            except (OSError, subprocess.TimeoutExpired) as error:
                reply = {"returncode": 1, "stdout": b"", "stderr": str(error).encode()}
            _send(sock, {key: base64.b64encode(value).decode() if isinstance(value, bytes)
                         else value for key, value in reply.items()})
        except (ConnectionError, KeyError, TypeError, ValueError):
            return
