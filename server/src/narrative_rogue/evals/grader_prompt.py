"""What the bake-off grader is told: its fixed system prompt, and the message for one episode.

Written for GPT-6 Sol through the Responses API, in the arbiter prompt's style (the prompting-gpt5
skill): everything fixed in the system prompt, the dynamic part last, XML tags for data, rules as
one flat list, the answer's shape in the bound schema (`evals.grader_schema`). The grades are the
arbiter's own scale (`arbiter.prompt.GRADE_SCALE`), so both judge on the same words.

The message shows the encounter exactly as the arbiter's user message did, rendered by the
arbiter's own `render_encounter`, so the grader sees the rolled truth and which beliefs are false;
then the judgement of the episode under review, and the case's band as its author's draft
expectation, which the grader may dispute.
"""

import json

from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.prompt import GRADE_SCALE, render_encounter
from narrative_rogue.evals.cases import EvalCase
from narrative_rogue.evals.records import CallRecord

__all__ = ["GRADER_SYSTEM_PROMPT", "grader_message"]

GRADER_SYSTEM_PROMPT = f"""\
<role>
You review verdicts in "Who Goes Through", a storybook game. A salt caravan's crew meets a \
threshold. The player chose who steps forward, how each of them stands, what each carries, the \
rite the crew performed beforehand and the customs the crew have sworn. A smaller model, the \
arbiter, judged what happens. You get the encounter exactly as the arbiter saw it, the arbiter's \
judgement, and the grade band the case's author expected. Give your own grade, and say whether \
the arbiter's grade is fair.
</role>

<world>
Everyone on this road, seen or unseen, keeps the law of the guest:
- Shared salt is a truce.
- The unseen are bound by the exact words of a promise.
- Leave is asked aloud before camping, pouring or digging.
</world>

<grades>
The whole encounter is graded on this scale, worst first:
{GRADE_SCALE}
</grades>

<rules>
- Grade from the encounter's facts. The rolled truth is real; reason from each part's why.
- A belief marked "false; known to you only" is wrong. The crew may act on it; the world does \
not bend to it.
- A plan nobody anticipated deserves credit when it makes sense in this scene.
- Judge what each piece would actually do, however grandly it is described.
- Only a fired cost that made its member break what the challenge forbids can cause a \
catastrophe.
- The band is the case author's draft expectation, written before any model ran. It may be \
wrong. Weigh it as one opinion and give the grade the facts support.
- fair is true when a careful judge could give the arbiter's grade from these facts, even if you \
would give another. It is false when the facts do not support that grade.
- Judge the verdict, not the writing.
</rules>
"""


def grader_message(case: EvalCase, encounter: Encounter, record: CallRecord) -> str:
    """The grader's message on the episode `record` holds: `encounter` (the case's own, as the
    arbiter saw it), the episode's judgement, and the case's band. `ValueError` for a call that
    holds no episode."""
    judgement = (record.episode or {}).get("judgement")
    if judgement is None:
        raise ValueError(f"{record.arm} {record.case} #{record.repeat} holds no episode to grade")
    low, high = case.band
    return "\n".join(
        (
            render_encounter(encounter),
            "<arbiter_judgement>",
            json.dumps(judgement, ensure_ascii=False),
            "</arbiter_judgement>",
            f"<author_band>{low} to {high}</author_band>",
        )
    )
