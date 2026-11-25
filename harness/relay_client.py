"""The sealed game's stand-in for the `claude` command under the Haiku judge: hands the call to
the launcher's relay on the loopback port it was given, and prints what the real CLI printed.

    relay_client.py <port> <claude arguments...>   (the prompt on stdin)
"""

import base64
import os
import sys

import relay


def main(argv: list[str]) -> int:
    port, arguments = int(argv[0]), argv[1:]
    reply = relay.ask(port, arguments, sys.stdin.buffer.read(), os.getcwd())
    sys.stdout.buffer.write(base64.b64decode(str(reply.get("stdout", ""))))
    sys.stderr.buffer.write(base64.b64decode(str(reply.get("stderr", ""))))
    return int(reply.get("returncode", 1))  # type: ignore[arg-type]


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
