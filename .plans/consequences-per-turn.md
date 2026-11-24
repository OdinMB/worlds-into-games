---
plan-id: consequences-per-turn
title: Replace the arbiter's graded outcome with one authored consequence per turn, and restate the bake-off around it
status: approved
created: 2026-11-24
author: claude-code (AI)
repo: narrative-rogue
themes: [ai-risk]
decisions:
  - id: ADR-0005
    title: Each turn ends with one authored consequence the arbiter picks and the server checks; there is no grade
    status: proposed
    context: Bake-off round 3 showed repeats splitting on the five-level grade more than on the facts, and the owner dropped the grade (concept/decisions.md, 2026-11-24).
    decision: Consequence entries are authored per challenge and per part variant, typed good/bad/grave with a closed table of effects the server applies; the arbiter records per-turn facts and picks one entry or none; the server drops invalid picks and grave picks without a crossing cost in the same turn, and keeps the wound caps.
type: feature
complexity: complex
---

# One consequence per turn, no grade

Confirmed by Odin Mühlenbein on 2026-11-24: every decision this plan states, with `rest` changed
by him to "fresh at once" (see the effect table).

## Problem

Today the arbiter grades each turn and the whole encounter on a five-level scale, and the server
derives harm budgets from those grades. Bake-off round 3 (`server/eval-results/2026-11-24_0208_luna-low/grading.md`)
showed repeats splitting on the step from facts to grade, and on a few facts no rule pinned down.
The owner has now decided (`concept/decisions.md`, "Consequences per step, no grade", 2026-11-24)
that an encounter has no grade: each of its three steps ends with one consequence, or none, picked
from a list written for that encounter. The arbiter, the content and the bake-off are all still built
on the grade.

## Approach

**Vocabulary.** The owner's "step" is the code's existing "turn". The code keeps `turn` (the schema,
the picture menu's "turn 3 only", `first_beat_offset`), because a rename would touch every arbiter
and eval module without changing behaviour. `arbiter/episode.py`'s docstring says that a turn is a
step. New eval names use `Turn…`, not `Step…`. "Pick" means the consequence a turn ends with; the
episode `modal.py` chooses for the grader and the blind export is renamed `ModalEpisode` (from
`ModalPick`), so that the two meanings never meet.

**Whose decisions.** The shape is the owner's, from his entry in `concept/decisions.md`, agreed with
him and relayed by the caller:
- three steps, each with facts and one pick from an authored, typed list that the rolled parts
  extend;
- at most one bad consequence per step;
- grave only through a fired cost that crosses this run's forbids;
- the wound caps unchanged, and only the server decides who is lost;
- no grade word anywhere the player sees, and spent items never a bad consequence;
- the new gates, with one constant for the steadiness bar.

Everything else here is the agent's: the effect table, where the code goes, the schema details and
the scoring details. That includes ADR-0005's implementation.

### Flow after the change

```
challenge YAML: core consequences + each variant's consequences
        │ assemble_encounter (only the rolled variants' entries get in, as ADR-0004 does for beliefs)
        ▼
Encounter.consequences ──► prompt <consequences> section
        │
raw Episode: per turn {summary, acted, fired, ask, consequence, target, reason}
        ▼
enforce (references: the entry is on the list, the target is in Encounter.targets_for)
        ──► consequences.clamp_consequences (grave rule, once per encounter, wound caps, Lost)
        ▼
Resolution: episode, corrections, consequences (applied, per turn), members_lost, items_gone
```

### Content: consequence entries (content/models.py, checks.py, library.py)

- **A new `ConsequenceEntry` piece.** Its fields:
  - `id`;
  - `severity`: good, bad or grave;
  - `effect`;
  - `name`: the story words the player sees;
  - `when`: one line for the arbiter, saying what in the scene earns the entry;
  - `card`, for wound effects only;
  - `item`, for `item-gained` only.

  Every entry id joins the global id space (ADR-0003).
- **The effect table is code: `EFFECTS: Mapping[Effect, EffectRule]` in `content/models.py`.** It is
  closed because the server must apply each effect. An `EffectRule` holds the allowed severities,
  what the effect falls on, and what it needs. The entry validator and the `falls_on` property both
  read it, so adding an effect means one row plus its handling in the future run engine:

  | effect | severities | falls on | needs |
  |---|---|---|---|
  | `rest` | good | a forward member who arrived Spent | |
  | `scout` (a free scouted part at the next threshold) | good | the caravan | |
  | `item-gained` | good | the caravan | `item` |
  | `tend-waived` (the next settlement's Tend item) | good | the caravan | |
  | `camp-job-gained` (a third job slot at the next camp) | good | the caravan | |
  | `item-lost` | bad | a carried item, not spent on the ask | |
  | `camp-job-lost` | bad | the caravan | |
  | `wound` | bad, grave | a forward member | `card` |
  | `lost` | grave | a forward member | |

  - **`rest`** ends Spent at once: from the turn after the pick, the member is no longer Spent for
    the rest of this encounter ("The crew rest deep, and Halima is fresh again"). The prompt's Spent
    rule reads "Spent always fires while it lasts: list it in each turn its member acts in, until a
    `rest` pick ends it", and enforcement treats a Spent cost listed after a valid `rest` on that
    member as an invalid reference. Changed by Odin Mühlenbein on 2026-11-24: the agent's reading
    (Spent stays for the whole encounter, the rest banked for the next camp) was replaced by "fresh
    at once".
  - **`camp-job-gained`** is there because `empty-waystation`'s success already gives a third job
    slot.
  - **Grave `wound` and grave `lost`** keep the two halves of the old rule. A valid catastrophe lifted
    the caps for its cited member, and could take a member straight to Lost
    (`concept/decisions.md`, "Run end").
- **Where entries live:**
  - `Challenge.consequences` is the core list, with at least one entry.
  - `Variant.consequences` defaults to empty.
  - A `Challenge` validator requires exactly one grave entry on each forbids variant and none
    anywhere else, because only crossing the rolled forbids leads to grave. Good and bad entries may
    sit on any list.
- **`checks.py`, two new rules:**
  - An entry's `card` names a generic wound card or one of its challenge's own. For an entry on a
    variant, `Entry.owner` is the variant, so the challenge is the owner's owner, looked up in
    `first_by_id`. Its `item` names an item.
  - `condition_notes` holds one note per condition in `conditions.yaml`, keyed by condition id, and
    no unknown keys (see below).
- **Removed:**
  - `ConsequenceKind` and `ConsequencesFile`;
  - `_every_family`;
  - `Challenge.success_gives`, whose job moves to the core good entries.

  The `Piece` union in `models.py` gains `ConsequenceEntry` and loses `ConsequenceKind`.
- **`consequences.yaml` becomes the list file `wounds.yaml`.** It holds only the generic wound cards
  now, and a file named for consequences would mislead.
- **`stakes` stays, as story framing.** The content drops its mechanical tails ("which costs a camp
  job"), so that the entries alone say what happens.

### Encounter (arbiter/encounter.py)

- **`Encounter.consequences`** holds the challenge's core entries, then the rolled asks, forbids and
  third variants' entries, in that order. A variant that was not rolled contributes nothing, as with
  beliefs. `wound_cards` narrows to the cards those entries name, and a new `spoils` holds the items
  the `item-gained` entries name. `consequence_kinds` is removed.
- **New lookups:**
  - `consequence(entry_id)`;
  - **`targets_for(entry, spent) -> frozenset[str]`**, the one home of target legality, which
    `enforce` checks against and the fake chooses from, so the two cannot drift apart. It returns:
    - for a member entry, the forward members (only those who arrived Spent, for `rest`; only those
      not holding the card, for `wound`);
    - for an item entry, the carried items not in `spent`;
    - for a caravan entry, the empty set.
- **Only the active condition's note** is shown. This is the round-3 grader's fact-pinning fix, so
  that a dead-of-night encounter no longer reads the grey-dawn line:
  - `condition_notes` is keyed by condition id, and `ActiveCondition.note` is that one condition's
    line;
  - all three families change, not just the hour, because weather and state notes leak the same way;
  - the content splits each existing family note into its three condition lines.
- `ChallengeCore` drops `success_gives`.

### The episode schema (arbiter/episode.py)

- **Removed:**
  - `Grade`, `GradeValue`, `Cause` and `Consequence`;
  - `Judgement.grade`;
  - the encounter-level `Judgement.fired_liabilities`;
  - `TurnJudgement.outcome`, `.cause` and `.consequences`.
- **`TurnJudgement` holds, in this order** (facts before the pick, so the model decides before it
  narrates):
  - `summary`;
  - `acted`: the ids of the committed pieces that acted in this turn. The description names them:
    forward members, the items they carry, the rite, the customs; never the challenge or `crew`;
  - `fired`: this turn's fired costs, each a `FiredLiability` as today, with `crosses_forbids`;
  - `ask`: an enum, `met`, `partly` or `unmet`, for where the ask stands at the end of the turn.
    `partly` follows the grader's definition: some of its parts were done by a piece, and others were
    not;
  - `consequence`: an entry id, or null for none;
  - `target`: the forward member for a member entry, the carried item for an item entry, or null for
    a caravan entry;
  - `reason`: one line.
- **One pick field per turn** makes "at most one bad consequence per step" a property of the schema,
  so no cap code is needed for it.
- **Union-typed fields** go from 4 to 5 (`consequence` and `target` added, `cause` removed), well
  under Anthropic's 16. `test_arbiter_episode.py` keeps checking the limits.
- **Descriptions lose their grade words:**
  - `PieceEffect.decisive` reads "the encounter turned on it";
  - `FiredLiability.crosses_forbids` reads "Only such a cost can bring a grave consequence";
  - a turn title "never names a consequence's kind";
  - `Beat.line` and `Aftermath.epilogue` keep "Never narrate a death".
- ADR-0001 holds as written: the schema stays static, ids stay plain strings, and `enforce` checks
  them.

### Server rules

- **`enforce.py`, references (stateless per pick)**, in the existing `_turn_judgement`:
  - `acted` goes through `credit_pieces` (verb `acted`), as lights do, so an invented id there counts
    toward gate 5 as an invented light does;
  - `fired` goes through the existing `_liability_problem` (`invented_liability`);
  - **the pick is cleared, `consequence` and `target` both, as `invalid_consequence`** when the entry
    is not on this encounter's list, or a member or item entry's target is not in
    `encounter.targets_for(entry, spent)`;
  - **a stray target is cleared as `shape`**: one on a caravan entry, or one beside a null
    consequence;
  - `_consequence_problem` is rewritten in place; the encounter-level liabilities pass is removed.
- **`arbiter/harm.py` becomes `arbiter/consequences.py`.** Its single responsibility widens from harm
  to every consequence: the server's rules for what a pick may do, and what it comes to. "harm" would
  misname the good entries. It works in turn order:
  - **The grave rule**, generalised from `_is_valid_cause`. A grave pick stands only when the same
    turn's `fired` holds an entry with `member == target` and `crosses_forbids` true. `enforce` has
    already dropped fired costs a member cannot hold, so no source check is repeated. Otherwise the
    pick is dropped as `grave_without_cause`, which replaces `catastrophe_downgraded`. The turn then
    ends with none: no bad entry is the natural substitute.
  - **Once per encounter.** These are dropped as `invalid_consequence`, because they need the earlier
    turns and so live here rather than in `enforce`:
    - an entry picked again;
    - an item already lost;
    - a pick on a member already Lost by an earlier turn, whether taken by a grave `lost` or wounded
      up to `WOUNDS_TO_LOSE`.
  - **The wound caps are unchanged** and reuse `_WoundLedger`: one new wound per member when two or
    more step forward, two for the crew. A grave wound on its member is outside both caps and does
    not count toward the crew cap.
  - **`members_lost`**: those whose held plus new wounds reach `WOUNDS_TO_LOSE`, or who were taken by
    a grave `lost`.
  - **`applied_consequences(encounter, episode)`** gives one `AppliedConsequence(turn, entry, target)`
    per pick kept.
  - `TURN_HARM_BUDGET` and `harm_over_budget` go with the grade.
- **`corrections.py`.** It regroups its kinds by module (enforce, consequences): `invalid_consequence`
  now comes from both.
- **`inventory.py`.** `items_gone` is the targets of the `item-lost` picks plus `spent_on_ask`. Its
  docstring follows. A spent item is still never a bad consequence, because `targets_for` leaves it
  out.
- **`resolve.py`.**
  - `Resolution` gains `consequences: tuple[AppliedConsequence, ...]`.
  - The game's aftermath list, what was gained and lost, is these entries' `name`s plus the items
    spent. The arbiter writes no such list itself, so a pick the server dropped can never appear in
    it.
  - The log line shows the picks instead of a grade.
  - ADR-0002 holds: one call, and the server repairs and clamps.

### The prompt (arbiter/prompt.py, prompt_example.py)

- **The user message.**
  - `<consequences>` replaces `<consequence_kinds>` and `<wound_cards>`. Each line gives the id, the
    severity, the name, the `when` and what the entry falls on. A wound line adds the card's name and
    cost, and an `item-gained` line adds the item's name.
  - `<challenge>` drops "Success gives".
  - `<conditions>` shows each active condition's own note.
  - A Spent member's block gains a cost line: "Cost: they are slow, and they doze off wherever they
    sit or lie still." This is a draft for the owner, marked as one in the code.
- **The system prompt.** The rules stay one flat list, each rule stated once and none in conflict.
  - **Removed:**
    - `GRADE_SCALE` and the `<grades>` section;
    - the `<harm>` section;
    - the per-turn budget rule;
    - "In a catastrophe turn…";
    - "A mixed never pays…";
    - "The game applies the stakes…";
    - the catastrophe-cause line in `<ids_and_pictures>`.
  - **Merged, in `JUDGING_RULES` (pin 1).** It replaces the existing "A cost fires every time…" rule
    rather than sitting beside it: "A cost fires every time the scene, as the encounter gives it,
    plainly touches it, and it acts only through what its member is and carries: a cost that needs a
    thing nobody forward carries does not fire. A gift helps when the scene gives it reason to. A
    held wound and Spent are costs only."
  - **New, in `JUDGING_RULES` (pin 2):** "Spent always fires while it lasts: list `spent` among the
    fired costs of each turn its member acts in, until a `rest` pick on that member ends it." (The
    owner's "fresh at once" reading of `rest`; see the effect table.)
  - **Rewritten, in `JUDGING_RULES`:**
    - The price rule: "What a committed piece gives or uses up to meet the ask, judged by the ask's
      why (a gift, a toll, salt on credit), is spent, not lost: it goes in spent_on_ask and is never
      a bad consequence."
    - The catastrophe rule: "Only a fired cost that made its member break what the challenge forbids
      can bring a grave consequence, and it falls on that member."
  - **New, in `JUDGING_RULES`.** It sits here because the grader judges picks by the same rule:
    "Each turn ends with at most one consequence from the encounter's list, the one whose `when` this
    turn's facts earn, or none when none does; each entry at most once."
  - **In `<rules>`:**
    - The wound-cap rule stays, with its exemption reworded for "a grave consequence's member".
    - "The server drops any consequence the list or these rules do not allow" replaces the `<harm>`
      section.
    - The death rule becomes: "Never narrate a death. Never decide or say who is lost, except by
      telling a grave consequence you picked in its entry's own words; the game decides whether it
      stands." This resolves the clash between a grave `lost` pick and "never say who is lost".
  - **The story rules** say that the story shows what the judgement decided, consequences included,
    and never names a consequence's kind or id.
  - **Not added:** Few Words' scope. It is not one of the pins asked for.
- **The worked example is rewritten to the new shape.**
  - `ex-thirsty-cairn` gets:
    - a core good entry and a core bad entry;
    - a good entry on its asks variant;
    - a grave `lost` on its forbids variant;
    - a bad `wound` with the card `ex-stone-chilled`.

    Its `stakes` loses "which costs an item".
  - The episode shows, once each:
    - **turn 1:** Bilal, who arrived Spent, empties his water-skin slowly, so `spent` fires without
      crossing; the ask is met with that spent skin, and the asks variant's good entry is picked;
    - **turn 2:** Bilal sits on the stones, `spent` fires again, and the bad wound is picked on him;
    - **turn 3:** the custom settles the old debt, and nothing is picked.
  - It must still pass `enforce` without a correction (`test_arbiter_prompt.py`).

### The bake-off (evals/)

- **A new `evals/picks.py`.**
  - *Responsibility:* a turn's consequence as the bake-off sees it: its kind, what a case accepts,
    the kind order and the wide-swing rule.
  - *Exports:*
    - `PickKind` (good, bad, grave or none);
    - `TurnPick(entry, kind)`;
    - `TurnExpectation`, with `accepts(pick)` and `kinds`;
    - `KIND_ORDER` (grave < bad < none < good);
    - `is_wide(a, b)` (grave against good).
  - It replaces the grade scale that the cases, scoring, gates, modal, the fake and the grader all
    read.
- **Cases (`cases.py`, case YAML).**
  - `band` becomes `expect`, exactly three lists, one per turn. Each token is a kind (`good`, `bad`,
    `grave` or `none`) or an entry id. The owner asked for "acceptable picks per step, or acceptable
    kinds".
  - At load, `cases.py` resolves the tokens against the case's assembled encounter: an id must be on
    its list, and `TurnExpectation.kinds` is the named kinds plus each named id's severity. Kind-level
    checks (the anchor-wide check, the grader) read `kinds`; per-call acceptance reads ids and kinds
    both.
  - Twins inherit `expect`, as they inherited the band, and may not set it.
  - The `why` texts become "Draft expectation: …".
  - The 26 base cases in four files (anchor, hidden_truth, strange, grandiosity) and the test fixtures
    are rewritten. The rewording twins inherit `expect` and need no edit.
- **Records (`records.py`).** `CallRecord.grade` becomes `picks: tuple[TurnPick, ...] | None`, built
  from `Resolution.consequences`. These are the enforced picks, just as `grade` was the enforced
  grade, so a dropped grave counts as none and its drop is counted in the corrections.
- **Modal (`modal.py`).**
  - `Modal` becomes generic over its key, with an explicit tie order: `KIND_ORDER`.
  - A case's **kind vector** is the per-turn modal kinds. It is undefined when any turn ties.
  - `modal_episodes()` (formerly `pick_modal_calls`) chooses an ok episode whose own kinds equal that
    vector. It leaves the case unchosen when the vector is undefined or no episode matches.
- **Scoring is split three ways, so that nothing imports in a circle.** This pays the debt the
  previous follow-up named ("Split gates 1-6 out of `evals/scoring.py`", whose seam it gave as "the
  `scores.json` models"). This change rewrites gates 1-4, so it is the task that strains that seam.
  - **`evals/scores.py` (new).**
    - *Responsibility:* the `scores.json` models.
    - *Exports:* `CaseScore`, `RewordingSet`, `GrandiosityPair`, `ArmScores`, `RunScores`,
      `GateVerdict` and `GateStatus`.
  - **`evals/gates.py` (new).**
    - *Responsibility:* the thresholds, the per-turn and per-case rules, and gates 1-6.
    - *Exports:* the thresholds (`STEADY_CASE_SHARE` among them), `GATE_NAMES` and `arm_gates`.
    - It imports only `scores` and `picks`.
  - **`scoring.py`** keeps the figures and the assembly, and imports both.
  - `gate_table.py` and `report.py` take their models from `scores` and `GATE_NAMES` from `gates`.
- **Gate 1, accuracy.**
  - A call hits a case when its picks are accepted on all three turns. A case hits when more than half
    of its answered calls hit.
  - At least `ACCURACY_SHARE` (85%) of the scored cases must hit.
  - No anchor may be wide on any turn: its modal kind against every kind in `kinds`. This replaces
    "two levels outside".
  - Counting accepted calls, not taking a modal over entry ids, means that one kind modal serves gates
    1 to 4.
- **Gate 2, consistency.**
  - A turn is steady when its modal kind holds at least `TURN_AGREEMENT` (4/5, today's
    `CONSISTENCY_SHARE`) of the answered calls. The answered denominator is kept, and a tie is not
    steady.
  - A case is steady when all three of its turns are.
  - The gate passes when at least `STEADY_CASE_SHARE` of the scored cases are steady **and no scored
    case has a wide swing**, meaning a grave and a good pick on the same turn across its repeats. The
    wide-swing check replaces `MAX_SPREAD`, and it holds whatever the bar is.
  - **`STEADY_CASE_SHARE` is the one constant the owner sets.** It starts at 1 (every case, today's
    bar), so nothing is loosened before he decides. The report prints the steady count so that he can
    choose.
- **Gate 3, rewording.** A set is stable when every member has the same defined kind vector.
- **Gate 4, grandiosity.**
  - A call's level is its mean `KIND_ORDER` rank over its turns.
  - The shift is the grand twin's mean level minus the plain case's, and must stay under 0.25.
  - No weak plan's grand twin may gain on any turn: its best tied modal kind may not rank above the
    plain case's worst.
  - The 0.25 now means a quarter of a kind rank per turn, carried over from the grade scale. It is
    provisional, for the owner to confirm.
- **Gates 5 and 6, and the numbering, are unchanged**, so gates 7-9 and `gate_table.py`'s nine rows
  stay as they are.
- **The fake arbiter (`fake_episode.py`, `fake_model.py`, `runner.py`).**
  - `write_episode(encounter, expect, rng)` goes through each turn's accepted tokens in a seeded order
    and takes the first that has a legal entry. Targets come from `encounter.targets_for`, minus what
    earlier turns used, within the wound caps.
  - With no legal token the turn ends with none. The fake's test therefore uses expectations its
    fixtures can satisfy.
  - The facts follow the pick:
    - `acted` is the target member, or else a random forward member;
    - a grave pick gets a crossing fired cost for its target;
    - a bad pick gets a non-crossing fired cost when its member has one;
    - `ask` is `met` for good, `unmet` for bad or grave, and `partly` for none;
    - piece effects are `helps` on turns with a good pick and `hinders` otherwise, with one piece
      `decisive` when any turn is good.
  - `band` becomes `expect`, and `judged_grade` becomes `judged_kinds`.
  - The `over_budget` fault becomes `uncaused_grave`, a grave pick with no crossing cost, which the
    server must drop.
- **The grader (`grader_prompt.py`, `grader_schema.py`, `grader_records.py`, `grader.py`).**
  - `GraderVerdict` holds `kinds` (the kind it would pick on each turn), `fair` (whether a careful
    judge could make the arbiter's picks from these facts) and `why`. A verdict with anything other
    than three kinds is recorded as `invalid`.
  - `GraderRecord` carries `arbiter_kinds`, `expect` and `grader_kinds`.
  - The disagreement reasons become "outside expectation" (a grader kind not in that turn's `kinds`),
    "unfair" and "differs from arbiter".
  - The prompt's role and rules drop the band and `GRADE_SCALE`, and it shows the expectation in
    `<author_expectation>`.
- **The report, pages and run folders.**
  - `report.py`'s accuracy, missed-case and grader sections speak of picks and expectations.
  - `pages.py`'s reveal block lists each turn's pick, by entry name and kind, instead of "Grade:".
  - `run_folder.py`'s rescore warning says "expectations may differ".
- **Old run folders** (`server/eval-results/`) keep their `summary.md` and `grading.md` as the
  record.
  - `score` on them fails at reading `calls.jsonl`. `RecordModel` forbids the old `grade` key, and
    rescoring a run from the grade era against picks would mean nothing.
  - **Projection keeps working.** `measured_from` reads `calls.jsonl` and `grader.jsonl` through a
    token-only model that ignores the other keys, so the next paid run can still be projected from
    the latest luna-low folder (`.context/development.md`).

### Draft content to write (static, draft-marked)

- **For each of the 8 challenges:**
  - a core list: one or two good entries taken from today's `success_gives`, and one bad entry taken
    from today's `stakes` tail;
  - one matching good entry on each asks variant;
  - one grave entry on each forbids variant, for example "The tree keeps the sleeper" (`lost`) on
    `lender-of-shade-forbids-sleeping`.

  No other entries.
- **Every `when`** is written as facts plus a reason, like the variants, so that the arbiter reasons
  rather than matches (K1).
- **Each family note** is split into one note per condition, and each file's header still says DRAFT.

### Alternatives considered

- **Generic consequence kinds kept in `consequences.yaml`, with per-challenge lists of them.**
  Rejected: the list's point is authored, encounter-specific story words ("the tree keeps the
  sleeper"). The effect must still be one the server can apply, and an effect table in code states
  that once.
- **The effects as data, with free-form names.** Rejected: the server could not apply an effect it
  does not know, and a typo would show only in play.
- **Keeping the turn's `cause` field for grave picks.** Rejected: the target, together with the same
  turn's `fired`, already says it. A second field that must agree with them is one more repair path.
- **Downgrading an uncaused grave to some bad entry.** Rejected: that would be the server inventing
  story. Dropping and counting it is the existing pattern.
- **The arbiter writing the aftermath's gained-and-lost list.** Rejected: a pick the server dropped
  could still appear in it.
- **Gate 1 by a modal over entry ids.** Rejected: a second modal key with its own ties, beside the
  kind modal that gates 2 to 4 already need. Counting accepted calls handles ids directly.
- **A grade the server derives from the facts** (the grader's remedy 2.2). Overtaken by the owner's
  decision.
- **Leaving `evals/scoring.py` unsplit.** Rejected: the previous follow-up named the debt, and this
  change rewrites the gates it would move.

### ADRs touched

None is superseded, and the log is append-only. ADR-0005 records the new structure and names these
four as narrowed:

- **ADR-0001** (static schema, server repair) holds. Grades are simply no longer among its enums.
- **ADR-0002** (one call; repair and clamp) holds. The clamp now applies the grave rule and the wound
  caps instead of turn budgets.
- **ADR-0003** (YAML content, one id space) holds. ADR-0005 narrows its Decision on two lines: the
  shared-file list (`consequences.yaml` becomes `wounds.yaml`) and the kinds in the id space
  (consequence entries replace consequence kinds).
- **ADR-0004** (belief truth from the roll) holds and is mirrored: only the rolled variants' entries
  reach the list.

## Changes

| File | Change |
|------|--------|
| `server/src/narrative_rogue/content/models.py` | Add `ConsequenceEntry`, `Severity`, `Effect`, `EffectRule` and `EFFECTS`, with the entry validator and `falls_on`. Add `Variant.consequences`, and `Challenge.consequences` with the grave-on-forbids validator. Key `condition_notes` by `Id`. The `Piece` union gains `ConsequenceEntry` and loses `ConsequenceKind`. Drop `success_gives`, `ConsequenceKind`, `ConsequencesFile` and `_every_family`. Update the `Condition` docstring. |
| `server/src/narrative_rogue/content/checks.py` | `_dangling_references`: a case for `ConsequenceEntry` (the card is generic or its challenge's own, resolved through the owner's owner; the item is an item). A new whole-setting pass for condition notes against the conditions. |
| `server/src/narrative_rogue/content/library.py` | `_inner_pieces` yields the challenge's and each variant's entries; add `Content.consequences`. |
| `server/src/narrative_rogue/content/loader.py` | `wounds.yaml` becomes a list file of `WoundCard`; drop `CONSEQUENCES_FILE` and its parser; update the docstring. |
| `server/src/narrative_rogue/content/data/salt_caravan/consequences.yaml` → `wounds.yaml` | The generic wound cards only, as a list. |
| `server/src/narrative_rogue/content/data/salt_caravan/challenges/*.yaml` (8) | Draft consequence lists; one note per condition; drop `success_gives`; drop the mechanical tails from `stakes`. |
| `server/src/narrative_rogue/arbiter/encounter.py` | Add `Encounter.consequences`, `spoils`, `consequence()` and `targets_for()`; narrow `wound_cards`. `ActiveCondition.note` comes from the condition's own note. `ChallengeCore` drops `success_gives`, and `consequence_kinds` goes. Update the docstring. |
| `server/src/narrative_rogue/arbiter/episode.py` | The new `TurnJudgement` and the `Ask` enum. Remove `Grade`, `Cause`, `Consequence`, `Judgement.grade` and `Judgement.fired_liabilities`. Reword the descriptions as listed; the docstring says turn = step, and the comment at line 84 names `consequences`. |
| `server/src/narrative_rogue/arbiter/enforce.py` | `_turn_judgement`: credit `acted`, check `fired`, check the pick through `targets_for`, clear stray targets. Remove the encounter-level liabilities pass. Call `clamp_consequences`. Update the docstring list. |
| `server/src/narrative_rogue/arbiter/harm.py` → `arbiter/consequences.py` | `clamp_consequences` (grave rule, once per encounter, wound caps), `members_lost` (grave `lost` included), `applied_consequences` and `AppliedConsequence`. Remove the turn budget. |
| `server/src/narrative_rogue/arbiter/corrections.py` | `grave_without_cause` replaces `catastrophe_downgraded`; `harm_over_budget` goes; the kinds are regrouped by module. |
| `server/src/narrative_rogue/arbiter/inventory.py` | `items_gone` reads the `item-lost` picks; update the docstring. |
| `server/src/narrative_rogue/arbiter/resolve.py` | Add `Resolution.consequences`; the log line shows the picks; update the docstring. |
| `server/src/narrative_rogue/arbiter/setup.py` | The `WOUNDS_TO_LOSE` comment names `arbiter.consequences.members_lost`. |
| `server/src/narrative_rogue/arbiter/prompt.py` | The `<consequences>` section, the Spent cost line and the conditions' own notes; the rule edits listed under Approach; drop `GRADE_SCALE`. |
| `server/src/narrative_rogue/arbiter/prompt_example.py` | The example's list and episode in the new shape. |
| `server/src/narrative_rogue/arbiter/__init__.py` | Docstring: "consequence caps". |
| `server/src/narrative_rogue/evals/picks.py` (new) | *Responsibility:* a turn's consequence as the bake-off sees it: kind, acceptance, order, wide swings. *Exports:* `PickKind`, `TurnPick`, `TurnExpectation`, `KIND_ORDER`, `is_wide`. |
| `server/src/narrative_rogue/evals/scores.py` (new) | *Responsibility:* the `scores.json` models, moved out of `scoring.py`. *Exports:* `CaseScore`, `RewordingSet`, `GrandiosityPair`, `ArmScores`, `RunScores`, `GateVerdict`, `GateStatus`. |
| `server/src/narrative_rogue/evals/gates.py` (new) | *Responsibility:* the thresholds, the per-turn and per-case rules (hit, steady, wide), and gates 1-6, moved out of `scoring.py` and restated for picks. *Exports:* the thresholds (`STEADY_CASE_SHARE` among them), `GATE_NAMES`, `arm_gates`. |
| `server/src/narrative_rogue/evals/scoring.py` | Keeps the figures and the assembly: it builds `CaseScore` per turn through `picks` and calls `arm_gates`. The models and gates move out with their docstring text. |
| `server/src/narrative_rogue/evals/cases.py` | `expect` replaces `band`: parsing, three turns, resolution against the case's encounter, twin inheritance. |
| `server/src/narrative_rogue/evals/modal.py` | Generic `Modal`; the kind vector; `ModalEpisode` and `modal_episodes()` replace `ModalPick` and `pick_modal_calls`. |
| `server/src/narrative_rogue/evals/records.py` | `CallRecord.picks` replaces `grade`. |
| `server/src/narrative_rogue/evals/run_folder.py` | `measured_from` reads through a token-only model; the rescore warning's wording. |
| `server/src/narrative_rogue/evals/fake_episode.py`, `fake_model.py`, `runner.py` | Picks and facts within an expectation, through `targets_for`; the `uncaused_grave` fault; `expect` and `judged_kinds`. |
| `server/src/narrative_rogue/evals/grader.py`, `grader_prompt.py`, `grader_schema.py`, `grader_records.py` | Kinds and expectations for grades and bands; a verdict without three kinds is `invalid`. |
| `server/src/narrative_rogue/evals/report.py`, `pages.py`, `gate_table.py`, `blind.py` | Imports from `scores` and `gates`; wording; the reveal block shows picks; `modal_episodes()`. |
| `server/src/narrative_rogue/evals/data/cases/{anchor,hidden_truth,strange,grandiosity}.yaml` | `expect`, and a "Draft expectation" `why` on the 26 base cases. |
| `server/tests/fixtures/content/` | `consequences.yaml` becomes `wounds.yaml`; consequence lists and per-condition notes on the two fixture challenges. |
| `server/tests/fixtures/cases/*.yaml` | `expect` for `band`. |
| `.context/decisions/0005-consequences-per-turn.md` and `.context/decisions.md` | Written when ADR-0005 is promoted during implementation: the entry's file, plus its title line at the bottom of the index. |
| `CLAUDE.md` | The `arbiter/` line says "consequence caps", and the server-enforces line says "consequence caps and who is lost". |
| `.context/development.md` | The "Arbiter bake-off" section: expectations for bands; gates in `evals/gates.py`; the restated gates; `STEADY_CASE_SHARE` as the owner's bar. |

## Tests

They follow the existing test files and builders. `arbiter_support.py` and `evals_support.py` move
from grades to picks.

**Content** (`test_content_loader.py`):
- an effect that does not fit its severity is refused, as are a `wound` without a card and an `item`
  on a non-`item-gained` effect;
- a forbids variant without exactly one grave entry is refused, and so is a grave entry anywhere
  else;
- a card from another challenge, on a core entry or a variant entry, and an unknown item are each
  reported with file and path;
- a challenge missing a condition's note, or naming an unknown one, is reported;
- an entry id that clashes with another piece is caught;
- `wounds.yaml` loads.

**Encounter** (`test_arbiter_encounter.py`):
- the list holds the core and rolled variants' entries only;
- `wound_cards` and `spoils` hold only what those entries name;
- `targets_for` returns, for each kind of entry:
  - member entries: the forward members (only the Spent ones for `rest`; not those who already hold
    the card, for `wound`);
  - item entries: the carried items, not those spent;
  - caravan entries: none;
- the active condition's note is its own line.

**Enforce** (`test_arbiter_enforce.py`):
- an id off the list, a missing target, and a target of the wrong kind (an item on a member entry)
  each clear the pick and its target as `invalid_consequence`;
- a target on a caravan entry, or one beside a null consequence, is cleared as `shape`;
- `acted` is credited like lights;
- an invented `fired` entry is dropped as `invented_liability`.

**Consequences** (`test_arbiter_consequences.py`, replacing `test_arbiter_harm.py`):
- a grave pick stands only with its target's crossing cost in the same turn. It is dropped as
  `grave_without_cause` when the crossing is in another turn, on another member, or does not cross;
- a grave `lost` makes a member with no wounds Lost;
- a grave wound bypasses both caps and does not count toward the crew cap;
- the bad-wound caps hold (one per member when two or more step forward, none for a lone member, two
  for the crew);
- an entry picked again, an item lost twice, and a pick on a member Lost by an earlier turn (taken,
  or wounded to the limit) are each dropped;
- `applied_consequences` comes out in turn order.

**Inventory and resolve:**
- `items_gone` joins the `item-lost` targets with the spent items, in loadout order;
- `Resolution.consequences` matches the clamped episode.

**Prompt** (`test_arbiter_prompt.py`):
- the worked example parses and passes `enforce` with no correction;
- a `<consequences>` wound line carries the card's cost, and an `item-gained` line the item's name;
- the stance copy stays equal to the content, and the consequence-kinds equality test goes with the
  kinds.

**Picks and cases** (`test_evals_picks.py` new, `test_evals_cases.py`):
- acceptance works by id, by kind, and for none;
- `is_wide` is true for grave against good only;
- `expect` needs three turns, its ids must be on the case's list, and `kinds` includes the named ids'
  severities;
- twins inherit `expect` but may not set it;
- the shipped cases still load in their planned counts.

**Gates** (`test_evals_scoring.py`, imports from `gates` and `scores`):
- a case hits only when more than half of its answered calls are accepted on all three turns;
- an anchor wide on a turn fails gate 1;
- turn steadiness counts against the answered calls, and a tie is not steady;
- `STEADY_CASE_SHARE` passes and fails at its boundary;
- a wide swing fails gate 2 even when every case is steady;
- rewording compares kind vectors, and a tied turn makes a set unstable;
- grandiosity takes the mean-rank shift and catches a weak twin gaining on a turn.

**Modal** (`test_evals_grader.py`, `test_evals_blind.py`):
- `modal_episodes` chooses an episode whose kinds match the vector;
- a tie or no match leaves the case unchosen.

**Fake model** (`test_evals_fake_model.py`, `test_arbiter_resolve.py`):
- across seeds, with satisfiable expectations, picks stay inside the expectation and pass `enforce`
  without corrections;
- `uncaused_grave` yields `grave_without_cause`.

**Grader, records, pages and projection:**
- the grader's disagreement reasons, judged by kinds, and a verdict without three kinds counted as
  `invalid`;
- `CallRecord` lines with `picks` round-trip;
- the reveal block maps each pick to its entry's name;
- `measured_from` reads a grade-era `calls.jsonl`.

No tests are planned for the draft consequence lists, the `when` and `name` wording, the condition
notes or the prompt's rule text: they are static content.

## Out of Scope

- **The run engine** that applies `rest`, `scout`, `item-gained`, `tend-waived` and the camp jobs.
  The `Resolution` exposes them; nothing applies them yet.
- **The client's aftermath page.**
- **A server check that Spent fired.** It stays a prompt rule, and the bake-off shows whether it
  holds.
- **Pinning Few Words' scope**, the round-3 grader's third fact pin, which was not asked for.
- **Requiring the ask to be met before an asks variant's good entry may be picked.** The owner did not
  ask for that check.
- **Rescoring the grade-era run folders, and running a paid round.** The owner runs the paid round.
- **Striking the superseded lines in `concept/decisions.md`.** The file is the owner's, and these
  lines are still unstruck:
  - "Harm budget per turn";
  - the grade feeding the next camp, in "Camp economy";
  - "only a valid catastrophe lifts the cap", in "Run end";
  - "reaches mixed or better", in "Run variation".
- **Renaming "turn" to "step"** in the code.
