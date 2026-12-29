"""The Claude Code CLI chat model, against a stand-in CLI script: what it passes the CLI, how the
CLI's JSON result becomes a structured reply with usage, and how its failures surface."""

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from worlds_into_games.engine.claude_cli import ClaudeCliChatModel, ClaudeCliError
from worlds_into_games.engine.cost import tracked_calls
from worlds_into_games.engine.llm import StructuredOutputError, generate_structured


class Word(BaseModel):
    word: str


# A stand-in for `claude`: records its arguments, its stdin and its system prompt file, then
# prints the result the test put in RESULT.
_FAKE_CLI = """
import json, sys
from pathlib import Path
here = Path(sys.argv[1])
args = sys.argv[2:]
prompt_file = Path(args[args.index("--system-prompt-file") + 1])
(here / "seen.json").write_text(json.dumps({
    "args": args, "stdin": sys.stdin.read(), "system": prompt_file.read_text(),
}))
result = json.loads((here / "result.json").read_text())
print(json.dumps(result["stdout"]))
sys.exit(result.get("code", 0))
"""


@pytest.fixture
def cli(tmp_path: Path):
    script = tmp_path / "fake_claude.py"
    script.write_text(_FAKE_CLI)

    def make(stdout: object, code: int = 0) -> ClaudeCliChatModel:
        (tmp_path / "result.json").write_text(json.dumps({"stdout": stdout, "code": code}))
        return ClaudeCliChatModel(command=(sys.executable, str(script), str(tmp_path)))

    return make


def seen(tmp_path: Path) -> dict:
    return json.loads((tmp_path / "seen.json").read_text())


SUCCESS = {
    "is_error": False,
    "result": '{"word": "halite"}',
    "structured_output": {"word": "halite"},
    "usage": {
        "input_tokens": 2,
        "cache_creation_input_tokens": 1500,
        "cache_read_input_tokens": 100,
        "output_tokens": 40,
    },
}


async def test_a_structured_call_returns_the_parsed_reply_with_its_usage(cli, tmp_path):
    with tracked_calls() as calls:
        reply = await generate_structured("Be brief.", "Salt?", Word, chat_model=cli(SUCCESS))
    assert reply == Word(word="halite")
    [usage] = calls
    assert usage.model == "claude-cli-haiku"
    assert (usage.input_tokens, usage.cache_read_tokens, usage.cache_write_tokens) == (
        1602, 100, 1500
    )
    assert usage.output_tokens == 40
    # Unpriced: the Claude account's usage, not OpenAI spend.
    assert usage.cost_usd == 0.0


async def test_the_cli_runs_headless_without_tools_with_the_prompts_and_schema(cli, tmp_path):
    await generate_structured("Be brief.", "Salt?", Word, chat_model=cli(SUCCESS))
    call = seen(tmp_path)
    args = call["args"]
    assert args[0] == "-p"
    assert args[args.index("--model") + 1] == "haiku"
    assert args[args.index("--effort") + 1] == "low"
    assert args[args.index("--tools") + 1] == ""
    assert args[args.index("--setting-sources") + 1] == ""
    assert "--no-session-persistence" in args
    assert json.loads(args[args.index("--json-schema") + 1]) == Word.model_json_schema()
    assert call["system"] == "Be brief."
    assert call["stdin"] == "Salt?"


async def test_a_reply_without_structured_output_is_an_unusable_reply(cli):
    stdout = {"is_error": False, "result": "Halite, I think.", "usage": {}}
    with pytest.raises(StructuredOutputError):
        await generate_structured("Be brief.", "Salt?", Word, chat_model=cli(stdout))


@pytest.mark.parametrize(
    ("stdout", "code"),
    [
        ({"is_error": True, "result": "Not logged in", "terminal_reason": "api_error"}, 0),
        ({"is_error": False, "result": "", "structured_output": {"word": "x"}}, 1),
        ("not json at all", 0),
    ],
)
async def test_a_failed_cli_is_a_transport_error(cli, stdout, code):
    with pytest.raises(ClaudeCliError):
        await generate_structured("Be brief.", "Salt?", Word, chat_model=cli(stdout, code))


async def test_a_missing_cli_is_a_transport_error():
    model = ClaudeCliChatModel(command=("no-such-claude-cli-here",))
    with pytest.raises(ClaudeCliError):
        await generate_structured("Be brief.", "Salt?", Word, chat_model=model)


def test_the_sync_path_answers_too(cli):
    reply = cli(SUCCESS).with_structured_output(Word).invoke("Salt?")
    assert reply == Word(word="halite")


# --- a CLI that never answers ---------------------------------------------------------------------

# A stand-in for `claude` that sleeps well past any test.
_SILENT_CLI = "import time\ntime.sleep(30)\n"


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[asyncio.subprocess.Process]:
    """Each CLI process a model starts, as it starts it."""
    processes: list[asyncio.subprocess.Process] = []
    real_start = asyncio.create_subprocess_exec

    async def recording(*args: Any, **kwargs: Any) -> asyncio.subprocess.Process:
        process = await real_start(*args, **kwargs)
        processes.append(process)
        return process

    monkeypatch.setattr(asyncio, "create_subprocess_exec", recording)
    return processes


def silent(tmp_path: Path, **fields: Any) -> ClaudeCliChatModel:
    script = tmp_path / "silent_claude.py"
    script.write_text(_SILENT_CLI)
    return ClaudeCliChatModel(command=(sys.executable, str(script)), **fields)


async def test_a_cancelled_call_kills_the_cli_and_waits_for_it(
    tmp_path: Path, started: list[asyncio.subprocess.Process]
):
    # As the telling's bound on an attempt, or a server shutdown, cancels a call.
    call = asyncio.create_task(silent(tmp_path).ainvoke("Salt?"))
    async with asyncio.timeout(10):
        while not started:
            await asyncio.sleep(0.01)
    call.cancel()
    with pytest.raises(asyncio.CancelledError):
        await call
    assert started[0].returncode is not None


async def test_a_cli_past_its_timeout_is_killed_and_a_transport_error(
    tmp_path: Path, started: list[asyncio.subprocess.Process]
):
    with pytest.raises(ClaudeCliError, match="took over"):
        await silent(tmp_path, timeout_s=0.5).ainvoke("Salt?")
    assert started[0].returncode is not None
