"""What the bake-off grader is told: its system prompt in a setting, and the message for one
episode.

Written for GPT-6 Sol through the Responses API, in the arbiter prompt's style (the prompting-gpt5
skill): everything fixed in the system prompt, the dynamic part last, XML tags for data, rules as
one flat list, the answer's shape in the bound schema (`evals.grader_schema`). The world and the
judging rules are the arbiter's own (the setting's `world`, `arbiter.prompt.judging_rules`), so both
judge on the same words, the rule for which consequence a turn ends with included.

The message shows the encounter exactly as the arbiter's user message did, rendered by the
arbiter's own `render_encounter`, so the grader sees the rolled truth, which beliefs are false and
the consequence list; then the judgement of the episode under review, the arbiter's picks as the
server kept them, each by its entry's id, kind and name, and the case's expectation as its
author's draft, which the grader may dispute.
"""

import json
from collections.abc import Iterable, Mapping, Sequence
from functools import cache
from typing import Any

from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.prompt import judging_rules, render_encounter
from worlds_into_games.content.setting import Setting
from worlds_into_games.evals.cases import EvalCase
from worlds_into_games.evals.picks import TurnPick
from worlds_into_games.evals.records import CallRecord

__all__ = ["grader_message", "grader_system_prompt"]


@cache
def grader_system_prompt(setting: Setting) -> str:
    """The grader's instructions for encounters in `setting`, built once for it."""
    words = setting.words
    crew = words.crew
    # `capitalize()` would lower a name inside it.
    crew = crew[:1].upper() + crew[1:]
    return f"""\
<role>
You review verdicts in a storybook game. {crew} meets a \
threshold. The player chose who steps forward, how each of them stands, what each carries, the \
{words.the_rite} the crew performed beforehand and the {words.customs} the crew have sworn. \
A smaller model, the arbiter, judged what happens: each of the encounter's three turns ends with \
one consequence from the encounter's list, or with none. You get the encounter \
exactly as the arbiter saw it, its consequence list included, the arbiter's judgement, \
its picks, and the picks the case's author expected. \
Say what kind of consequence you would end each turn with, and whether the arbiter's picks are fair.
</role>

<world>
{setting.world}
</world>

<kinds>
A consequence's kind is its severity on the encounter's list: good, bad or grave. A turn that \
ends with no consequence is none.
</kinds>

<rules>
- Judge from the encounter's facts, by the arbiter's own rules:
{judging_rules(setting)}
- The author's expectation is a draft, written before any model ran. It may be wrong. Weigh it \
as one opinion and pick what the facts support.
- Give exactly one kind per turn, three in all, in turn order.
- fair is true when a careful judge could make the arbiter's picks from these facts, even if you \
would pick otherwise. It is false when the facts do not support them.
- Judge the verdict, not the writing.
</rules>
"""


def grader_message(case: EvalCase, encounter: Encounter, record: CallRecord) -> str:
    """The grader's message on the episode `record` holds: `encounter` (the case's own, as the
    arbiter saw it), the episode's judgement, the arbiter's picks and the case's expectation.
    `ValueError` for a call that holds no episode."""
    judgement = (record.episode or {}).get("judgement")
    if judgement is None or record.picks is None:
        raise ValueError(f"{record.arm} {record.case} #{record.repeat} holds no episode to grade")
    turns = judgement.get("turns") or []
    return "\n".join(
        (
            render_encounter(encounter),
            "<arbiter_judgement>",
            json.dumps(judgement, ensure_ascii=False),
            "</arbiter_judgement>",
            "<arbiter_picks>",
            *_pick_lines(record.picks, turns, encounter),
            "</arbiter_picks>",
            "<author_expectation>",
            *_expectation_lines(case),
            "</author_expectation>",
        )
    )


def _pick_lines(
    picks: Sequence[TurnPick], turns: Sequence[Mapping[str, Any]], encounter: Encounter
) -> Iterable[str]:
    """Each turn's kept pick: its entry's id, kind and name, and what it falls on; or none."""
    for number, pick in enumerate(picks, start=1):
        if pick.entry is None:
            yield f"- Turn {number}: none"
            continue
        entry = encounter.consequence(pick.entry)
        name = f" {entry.name}" if entry else ""
        target = turns[number - 1].get("target") if number <= len(turns) else None
        on = f" Falls on: {target}." if target else ""
        yield f"- Turn {number}: {pick.entry} ({pick.kind}):{name}{on}"


def _expectation_lines(case: EvalCase) -> Iterable[str]:
    """Each turn's accepted tokens: kinds, or ids from the consequence list."""
    for number, turn in enumerate(case.expect, start=1):
        yield f"- Turn {number}: {' or '.join(turn.tokens)}"
