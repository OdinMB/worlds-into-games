"""A chat model that answers through the Claude Code CLI on this machine (`claude -p`), for
development without OpenAI spend (ARBITER=haiku, ADR-0022).

It runs headless, with no tools, no settings files and no saved session, the call's own system
prompt in place of Claude Code's, and the structured output's JSON schema passed as
`--json-schema`, so the CLI validates the reply against it. It uses the machine's Claude Code
login: a cloud session's, or the owner's own. It never streams, so a caller times only the whole
call.

Like the real integrations, `with_structured_output(schema, include_raw=True)` gives
`{"raw", "parsed", "parsing_error"}`: the raw `AIMessage` carries the reply's JSON as content and
the CLI's reported tokens as `usage_metadata`, under a model name no price is listed for, so its
cost is tracked as zero (it is the Claude account's usage, not OpenAI's). A CLI that cannot run,
times out or reports an error raises `ClaudeCliError`, a transport error the caller retries or
fails on.
"""

import asyncio
import contextlib
import json
import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel, LanguageModelInput
from langchain_core.messages import AIMessage, BaseMessage, SystemMessage
from langchain_core.messages.ai import UsageMetadata
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel, ValidationError

from worlds_into_games.engine.llm import CLAUDE_CLI_EFFORT, CLAUDE_CLI_MODEL

__all__ = ["ClaudeCliChatModel", "ClaudeCliError"]

_COMPLETED: dict[str, Any] = {"finish_reason": "completed", "normalized_finish_reason": "stop"}


class ClaudeCliError(RuntimeError):
    """The CLI could not be run, timed out, or reported an error instead of a reply."""


def _text(content: str | list[str | dict[str, Any]]) -> str:
    if isinstance(content, str):
        return content
    return "".join(
        block if isinstance(block, str) else str(block.get("text") or "") for block in content
    )


class ClaudeCliChatModel(BaseChatModel):
    """Answers structured calls through `claude -p` with `cli_model` (Haiku by default)."""

    cli_model: str = CLAUDE_CLI_MODEL
    effort: str = CLAUDE_CLI_EFFORT
    # The command that starts the CLI; tests put a stand-in script here.
    command: tuple[str, ...] = ("claude",)
    # A backstop for a caller that sets no bound of its own. The game's telling cancels an attempt
    # sooner (run/telling.py's ATTEMPT_TIMEOUT_S, 120 s), which kills the CLI too, so its own
    # bound decides how long an attempt may take. Should this backstop fire, its ClaudeCliError
    # is retried like any other of the CLI's (engine/retry.py's transient classes).
    timeout_s: float = 300.0
    # The schema `with_structured_output` bound; a plain call has none.
    reply_schema: type[BaseModel] | None = None

    @property
    def model_name(self) -> str:
        """The name the call's usage is tracked under: unpriced, so its cost counts as zero."""
        return f"claude-cli-{self.cli_model}"

    @property
    def _llm_type(self) -> str:
        return "claude-cli"

    def with_structured_output(
        self,
        schema: dict[str, Any] | type,
        *,
        include_raw: bool = False,
        **kwargs: Any,
    ) -> Runnable[LanguageModelInput, dict[str, Any] | BaseModel]:
        if not isinstance(schema, type) or not issubclass(schema, BaseModel):
            raise ValueError(f"{type(self).__name__} takes Pydantic schemas only, not {schema!r}")
        bound_schema: type[BaseModel] = schema
        bound = self.model_copy(update={"reply_schema": bound_schema})

        def parse(raw: BaseMessage) -> dict[str, Any] | BaseModel:
            try:
                parsed: BaseModel | None = bound_schema.model_validate_json(_text(raw.content))
                error: Exception | None = None
            except ValidationError as invalid:
                parsed, error = None, invalid
            if include_raw:
                return {"raw": raw, "parsed": parsed, "parsing_error": error}
            if error is not None:
                raise error
            return parsed  # type: ignore[return-value]

        return bound | RunnableLambda(parse)

    # --- the call ---------------------------------------------------------------------------------

    def _arguments(self, system_prompt_file: Path) -> list[str]:
        executable = shutil.which(self.command[0]) or self.command[0]
        arguments = [
            executable,
            *self.command[1:],
            "-p",
            "--model", self.cli_model,
            "--effort", self.effort,
            "--output-format", "json",
            "--tools", "",
            "--setting-sources", "",
            "--no-session-persistence",
            "--system-prompt-file", str(system_prompt_file),
        ]
        if self.reply_schema is not None:
            arguments += ["--json-schema", json.dumps(self.reply_schema.model_json_schema())]
        return arguments

    def _result(self, returncode: int, stdout: bytes, stderr: bytes) -> ChatResult:
        try:
            data = json.loads(stdout)
        except json.JSONDecodeError:
            data = None
        if not isinstance(data, dict):
            raise ClaudeCliError(
                f"claude -p exited {returncode} without a JSON result: {stderr.decode()[-500:]}"
            )
        if returncode != 0 or data.get("is_error"):
            raise ClaudeCliError(
                f"claude -p failed ({data.get('terminal_reason') or returncode}):"
                f" {str(data.get('result'))[:500]}"
            )
        structured = data.get("structured_output")
        content = json.dumps(structured) if structured is not None else str(data.get("result", ""))
        message = AIMessage(
            content=content,
            usage_metadata=_usage(data.get("usage") or {}),
            response_metadata={"model_name": self.model_name, **_COMPLETED},
        )
        return ChatResult(generations=[ChatGeneration(message=message)])

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        system, user = _split(messages)
        with tempfile.TemporaryDirectory(prefix="claude-cli-") as folder:
            prompt_file = Path(folder) / "system.md"
            prompt_file.write_text(system, encoding="utf-8")
            try:
                done = subprocess.run(
                    self._arguments(prompt_file),
                    input=user.encode(),
                    capture_output=True,
                    cwd=folder,
                    timeout=self.timeout_s,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as error:
                raise ClaudeCliError(f"claude -p could not answer: {error}") from error
        return self._result(done.returncode, done.stdout, done.stderr)

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        system, user = _split(messages)
        with tempfile.TemporaryDirectory(prefix="claude-cli-") as folder:
            prompt_file = Path(folder) / "system.md"
            prompt_file.write_text(system, encoding="utf-8")
            try:
                process = await asyncio.create_subprocess_exec(
                    *self._arguments(prompt_file),
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=folder,
                )
            except OSError as error:
                raise ClaudeCliError(f"claude -p could not start: {error}") from error
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(user.encode()), self.timeout_s
                )
            except BaseException as error:
                # Whatever ends the wait, this call's own timeout or a cancellation from outside
                # (the telling's bound on an attempt, a server shutdown), the CLI must not outlive
                # the call; on Windows it would also keep the temporary folder, its working
                # directory, from being removed.
                await _stop(process)
                if isinstance(error, TimeoutError):
                    raise ClaudeCliError(f"claude -p took over {self.timeout_s:.0f}s") from error
                raise
        return self._result(process.returncode or 0, stdout, stderr)


async def _stop(process: asyncio.subprocess.Process) -> None:
    """Kill the CLI if it still runs, and wait until it has exited."""
    if process.returncode is None:
        with contextlib.suppress(ProcessLookupError):
            process.kill()
    await process.wait()


def _split(messages: Sequence[BaseMessage]) -> tuple[str, str]:
    """The system prompt and the rest of the conversation, as the CLI takes them."""
    system = "\n\n".join(_text(m.content) for m in messages if isinstance(m, SystemMessage))
    user = "\n\n".join(_text(m.content) for m in messages if not isinstance(m, SystemMessage))
    return system, user


def _usage(reported: dict[str, Any]) -> UsageMetadata:
    """The CLI's reported tokens in LangChain's shape: input counts cache reads and writes too."""
    cache_read = int(reported.get("cache_read_input_tokens") or 0)
    cache_write = int(reported.get("cache_creation_input_tokens") or 0)
    input_tokens = int(reported.get("input_tokens") or 0) + cache_read + cache_write
    output_tokens = int(reported.get("output_tokens") or 0)
    return UsageMetadata(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=input_tokens + output_tokens,
        input_token_details={"cache_read": cache_read, "cache_creation": cache_write},
    )
