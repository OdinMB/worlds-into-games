"""The exact text the models are sent, held byte for byte in `fixtures/prompt/`: the arbiter's
system prompt, the grader's, and two whole user messages. No source file shows the whole prompt,
and paid results are recorded by prompt version, so a change nobody meant must be seen, a library's
new way of writing the output schema included (`PROMPT_VERSION_HELD`).

These are expected results, not generated files. When the prompt is meant to change, copy the new
text from the file the failing test names over the held one, set the version, and say in the commit
that the arbiter needs its bake-off again."""

from collections.abc import Callable
from pathlib import Path

import pytest

from tests.arbiter_support import assemble, broker_setup, dune_setup
from tests.run_support import shipped_content
from worlds_into_games.arbiter.prompt import prompt_version, render_encounter, system_prompt
from worlds_into_games.evals.grader_prompt import grader_system_prompt

HELD = Path(__file__).parent / "fixtures" / "prompt"
PROMPT_VERSION_HELD = "04f0e93f404e"

SENT: dict[str, Callable[[], str]] = {
    "system.md": lambda: system_prompt(shipped_content().setting),
    "grader.md": lambda: grader_system_prompt(shipped_content().setting),
    "dune.md": lambda: render_encounter(assemble(dune_setup())),
    "broker.md": lambda: render_encounter(assemble(broker_setup())),
}


@pytest.mark.parametrize("name", list(SENT))
def test_the_text_sent_is_the_held_one_byte_for_byte(name: str, tmp_path: Path) -> None:
    sent = SENT[name]().encode("utf-8")
    held = HELD / name
    if held.is_file() and held.read_bytes() == sent:
        return
    now = tmp_path / name
    now.write_bytes(sent)
    pytest.fail(f"the text sent is not the one in {held}; what is sent now: {now}")


def test_the_prompt_version_is_the_one_the_paid_results_carry() -> None:
    assert prompt_version(shipped_content().setting) == PROMPT_VERSION_HELD
