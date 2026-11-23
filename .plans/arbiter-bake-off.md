---
plan-id: arbiter-bake-off
title: Arbiter core, draft Salt Caravan content and the arbiter bake-off harness
status: approved
created: 2026-11-23
author: claude-code (AI)
repo: narrative-rogue
themes: [ai-risk, cost]
decisions:
  - id: ADR-0001
    title: The episode schema is static; encounter ids are checked and repaired by the server
    status: proposed
    context: The arbiter must only use this encounter's actors, pieces and pictures, and the provider compiles each new structured-output schema before first use.
    decision: Bind one fixed, count-permissive Episode schema with string ids and enum grades; the server checks every id and count against the assembled encounter and repairs or drops what does not fit.
  - id: ADR-0002
    title: One arbiter call per encounter; the server repairs and clamps instead of re-rolling
    status: proposed
    context: The game makes exactly one call per encounter, and harm caps, wound caps and the catastrophe rule are the server's to enforce.
    decision: resolve_encounter makes one structured call on the model it is given, with no validation retry and no fallback; a parsed episode is repaired and clamped with every change recorded, and only an unrepairable one fails, as a typed ArbiterFailure carrying usage and timing.
  - id: ADR-0003
    title: Game content is YAML inside the package, one global id space, validated at load
    status: proposed
    context: All content is authored before release, fixed at ship, and referenced by id from loadouts, episodes and eval cases.
    decision: Content lives as YAML under narrative_rogue/content/data/<setting>/, loaded into strict Pydantic models with every id (including traits, variants, clues and rumours) unique across all kinds and all cross-references checked at load.
  - id: ADR-0004
    title: Clues and rumours point at part variants, and their truth is derived from the roll
    status: proposed
    context: A run carries 0-2 false rumours, and the arbiter alone must know which beliefs are false.
    decision: Each clue or rumour names the variant id it points at; at assembly a belief is true when that variant was rolled, so false rumours are flagged by the roll, never by hand.
type: feature
complexity: complex
---

# Arbiter core, draft Salt Caravan content and the arbiter bake-off

Confirmed by Odin Mühlenbein on 2026-11-23: every decision this plan states

## Problem

The game's one in-run model call, encounter resolution, does not exist yet, and its premise is
unproven: does a small-tier model (Haiku 5.5, GPT-6 Luna) judge open-ended encounters fairly and
consistently, and write episodes worth watching? `concept/decisions.md` makes the model choice a
hypothesis until a bake-off of about 30 encounters settles it, and nothing else should be built on
an unproven judge.

## Approach

Build the arbiter as the code the game will use, the draft content it needs, and an eval CLI that
drives that same arbiter code across model arms. Nothing is a test-only copy: the harness calls
`arbiter.resolve_encounter()`, which calls `engine.llm.generate_structured()`; a dry run swaps only
the chat model for a fake one.

`concept/decisions.md` overrides the DOCS where they differ: no sealed order, no hand-overs, no
stance targets, the Salt Caravan setting, wounds and Lost instead of the old harm ladder, no free
text (so the DOCS' injection probes become "grandiosity" probes on content descriptions, and the
"plain restatement of intent" field is gone).

### Flow

```
eval case (YAML)  ──┐
                    ├─ evals.cases.build_encounter ─► EncounterSetup (+ overrides / shuffle)
content (YAML) ─────┘                                   │
                                     arbiter.encounter.assemble_encounter
                                                        ▼
                         Encounter (self-contained: holds every fact, list and menu it needs)
                                                        │
              arbiter.resolve.resolve_encounter ── arbiter.prompt ── engine.generate_structured
                                                        ▼
                                     raw Episode ─► arbiter.enforce (references, shape)
                                                        │            └► arbiter.harm (budget, caps)
                                                        ▼
            Resolution (enforced episode, corrections, members lost, usage, timing)
            or ArbiterFailure (kind, stop reason, usage, timing)
                                                        │
              evals.runner (arms × cases × repeats) ─► calls.jsonl ─► evals.scoring ─► summary.md
                                                                     └► evals.report (blind pairs)
```

### Ids

Every content id is kebab-case and unique across all kinds (ADR-0003): challenges, variants,
clues, rumours, hooks, vignettes, crew, traits, items, rites, customs, stances, conditions,
consequence kinds, wound cards, mood plates. By convention a challenge's inner ids start with the
challenge id (`seven-ropes-asks-greeting`); the loader checks uniqueness, not the prefix. The
arbiter cites pieces by these bare ids, which is why one id space is needed. Picture ids are a
separate namespace (`crew.<id>`, `item.<id>`, `rite.<id>`, `custom.<id>`, `challenge.<id>.main`,
`vignette.<id>`, `mood.<id>`), unique among pictures.

### arbiter/: the encounter-resolution core

- **`EncounterSetup`** is what the game selects (later the run engine, now an eval case): challenge
  id; the rolled variant id per slot; condition ids (at most one per family); the run-tied hook id
  and its subject id, or none; the roster, each member with wound ids, scar trait ids and a weary
  flag; the beliefs held (clue ids, rumour ids, scouted slot names); and the loadout: 1-3 forward
  members, each with a stance and 0-2 item ids, 0-1 rite, and the sworn customs.
- **`assemble_encounter(content, setup) -> Encounter`** resolves every id to its content and keeps
  only the rolled variants, so the non-rolled ones never reach the prompt. It derives belief truth
  from the roll (ADR-0004): a clue or rumour is true when its variant was rolled, and a scouted
  slot shows its rolled variant. It marks a weary forward member as Spent, adds the short-handed
  note when one member steps forward, and builds the picture menu. It also copies in the
  consequence kinds and the valid wound cards (the generic ones plus this challenge's two), so
  `enforce` and the prompt need nothing but the `Encounter`. Any inconsistent setup raises
  `SetupError` with every problem listed:
  - an unknown id of any kind;
  - a variant that is not in its slot;
  - two conditions of one family;
  - a hook whose subject does not meet its requirement;
  - more than 3 forward;
  - a member not in the roster or already Lost;
  - an item committed twice or more than 2 per member;
  - an unknown stance, rite or custom.

  One item id may be committed once per encounter; duplicate item instances are a run-engine
  question.
- **Picture menu**:
  - the challenge's main plate;
  - the rolled variants' reveal vignettes (turn 3 only);
  - the shared mood plates;
  - forward members' portraits;
  - committed items' pictures;
  - the rite's scene;
  - the customs' emblems.

  Each entry has an id, a one-line description and its allowed turns.
- **Episode schema** (`arbiter/episode.py`, static, ADR-0001). The judgement comes first. Counts
  are not constrained in the bound schema except where a provider supports it; `enforce` repairs
  them.
  - `judgement`:
    - `pieces`: piece id, effect (`decisive|helps|neutral|hinders|backfires`), reason.
    - `fired_liabilities`: member, source (a trait id, a held wound id, or `spent`),
      `crosses_forbids`, reason.
    - `turns`: one per turn, each with an outcome on the five-grade scale, a summary, a `cause`
      and its `consequences`. `cause` is a `{member, source}` pair that must match an entry of
      `fired_liabilities`; it is required for a catastrophe and ignored otherwise. Each
      consequence has a kind, a member, and an item or a wound card id.
    - `grade`: the overall grade.
    - `deciding`: lines for the reveal page.
  - `turns`: each has a `title` and its `beats`. A beat is actor, action, target, item, `lights`
    (the committed piece ids that come into play here), one `line`, `pictures` from the menu, and
    an optional `close_up` item.
  - `aftermath`: an epilogue line, one picture, and debrief lines (member, line).
  - Docstrings and field descriptions are prompt text sent on every call. Engineer notes go in
    comments above the class.
  - `first_beat_offset(json_text)` lives here too, because it knows the schema's shape. It finds
    where the top-level `turns[0].beats[0]` object closes, skipping `judgement.turns` and braces
    inside strings.
  - Before binding, the implementer checks both providers' structured-output JSON-Schema limits:
    the `claude-api` skill for Anthropic, and langchain-openai's source in the venv for OpenAI.
- **`enforce(episode, encounter) -> EnforcedEpisode`** (ADR-0002) repairs the episode and records
  one `Correction(kind, where, detail)` per change:
  - **`invented_reference`:**
    - a beat whose actor is not a forward member, the challenge or `crew` is dropped;
    - the following are removed or set to none: an item the actor does not carry, a `target` that
      is not an actor id or a committed item, a `lights` id that is not a committed piece, a
      `close_up` that is not a committed item, a piece assessment of an uncommitted piece, and a
      debrief line for someone who is not forward.
  - **`invented_liability`:** a fired liability is removed when its member is not forward, or the
    member lacks the source (Spent counts only when the member is weary).
  - **`invalid_consequence`:** a consequence is removed when its kind or wound card is not on the
    encounter's lists, or its member is not forward, or the item is not carried by that member.
  - **`bad_picture`:** a picture not on the menu, or outside its allowed turns, falls back as
    follows:
    - to the actor's portrait for a member;
    - to the main plate for the challenge, for `crew`, and for the aftermath.
  - **`shape`:**
    - beats beyond 5 per turn, pictures beyond 2 per beat, `deciding` lines beyond 3, and
      duplicate debrief lines are trimmed;
    - a beat with no picture gets the fallback above.
  - Harm goes through `arbiter/harm.py`.
  - Two cases cannot be repaired, and both raise `EpisodeRejected`:
    - an episode whose judgement or narration does not have exactly 3 turns;
    - a turn left without beats.
- **`arbiter/harm.py`** holds the tunable rules as module constants and pure functions:
  - One harm step is one wound or one item lost; each kind's steps come from `consequences.yaml`.
  - Turn budget for crew harm: 0 steps for success or triumph, ≤1 for mixed, ≤2 for setback.
  - **Catastrophe rule:**
    - A catastrophe turn is valid only when its `cause` matches a surviving fired liability of a
      forward member with `crosses_forbids` true.
    - Otherwise the turn becomes a setback (`catastrophe_downgraded`) and is clamped as one.
    - An overall catastrophe grade with no valid catastrophe turn becomes setback.
  - **The cited member in a valid catastrophe:**
    - Harm to the cited member in that turn is exempt from the turn budget and from both wound
      caps, and those wounds do not count toward the crew cap for anyone else.
    - Harm to anyone else in that turn keeps the setback budget.
    - This is this plan's reading of "lifts the cap, for the cited member only".
  - **Wound caps per encounter:**
    - ≤1 new wound per member when 2+ step forward; a lone member has no per-member cap.
    - ≤2 new wounds for the whole crew.
    - The earliest harm is kept and the latest dropped: turn 1 before turn 2, and within a turn in
      list order (`harm_over_budget`, `wound_cap`).
  - **`members_lost(encounter, episode)`:**
    - A member with 2+ unscarred wounds after the encounter is Lost.
    - The server decides this. The schema has no field for it, and the prompt tells the arbiter
      never to narrate a death.
- **`arbiter/prompt.py`**:
  - **The system prompt** covers:
    - the law of the guest;
    - the five grades;
    - the harm budget, the caps and the catastrophe rule;
    - how ids, `lights`, `cause` and pictures work;
    - "never narrate a death or decide who is lost";
    - "a mixed never pays what the challenge gives";
    - one compact worked example episode, on an example-only challenge that no eval case uses.
  - **`render_encounter(encounter)`** writes the user message, including the consequence list and
    wound cards. False beliefs are marked "false; known to you only".
  - **`PROMPT_VERSION`** is a short hash of the system prompt plus the bound schema's JSON. It is
    recorded with the model id beside every result.
- **`arbiter/resolve.py`**: `async resolve_encounter(encounter, *, chat_model=None, tier=small,
  backup=False, effort=None, measure_stream=True) -> Resolution`.
  - **The call:**
    - It makes one `generate_structured` call with `max_attempts=1` and
      `max_tokens=ARBITER_MAX_OUTPUT_TOKENS` (8000, provisional until the bake-off sets it).
    - It owns the call's measurement: it starts its own cost tracking around the call and stops it
      after, and it creates the `StreamTimer`.
    - Then it runs `enforce` and `members_lost`.
  - **Failures:**
    - `LLMRefusal`, `StructuredOutputError` (with `truncated` when the stop reason is the length
      limit) and `EpisodeRejected` are re-raised as `ArbiterFailure(kind, stop_reason, usage,
      timing)`, so a failed call's tokens still count toward cost and the spend cap.
    - Transport errors propagate unchanged.
  - **No fallback:** it never falls back to the backup model. Routing a refusal to the backup, as
    the comment in `engine/llm.py` describes, belongs to the game's future API caller, which calls
    `resolve_encounter` a second time with `backup=True`. Bake-off arms must never fall back.

### engine/: small additions the game needs too

- **Errors** (`engine/llm.py`):
  - `LLMRefusal` covers Anthropic's `stop_reason == "refusal"` and OpenAI's refusal field in the
    raw message.
  - `StructuredOutputError(ValueError)` carries `stop_reason`: Anthropic `max_tokens`; OpenAI
    `length`, or Responses `incomplete` / `max_output_tokens`. The implementer confirms the OpenAI
    fields in langchain-openai's source.
  - Callers that catch `ValueError` keep working.
- **Effort** (`engine/llm.py`):
  - One private `_effort_kwargs(provider, effort)` builds the provider's shape (`{"effort": e}` or
    `{"reasoning": {"effort": e}}`). `MODEL_CONFIG` and `BACKUP_MODEL_CONFIG` use it for their
    defaults, so the shapes are written once.
  - `effort_overrides(tier, backup, effort)` and `model_id(tier, backup)` are public.
  - Models stay addressed by tier and backup flag. A named model registry becomes worth it when a
    third provider (DeepSeek, Qwen) is added; that change is named here as debt, not done now.
- **Callbacks** (`engine/llm.py`): `generate_structured` gains one generic seam, `callbacks: list
  [BaseCallbackHandler] | None`. They are passed as `config={"callbacks": ...}`, and when the
  function builds the model itself it sets `streaming=True`. An injected chat model that does not
  stream fires no token callbacks.
- **`engine/streaming.py`** (new) holds `StreamTimer`, a callback handler that records the time of
  the first token of any kind (thinking included) and a timeline of (time, cumulative visible
  characters). `StreamTimer.time_at_offset(n)` gives the time the visible text reached `n`
  characters. `resolve_encounter` combines it with `first_beat_offset` for the estimated time to
  first beat.
- **Cost** (`engine/llm.py`):
  - `LLMUsage` gains `cache_read_tokens`.
  - `calculate_cost` prices `input − cache_read` at the input rate and `cache_read` at the
    model's `cache_read` rate. Both providers' `input_tokens` already include cached tokens, so
    cache reads are not charged twice.
  - An injected chat model's usage is tracked under its own `model_name`/`model` attribute. This
    means the dry run's fake uses the same cost path.
- **Prices** (`COST_PER_MILLION`): filled only from official list prices the implementer verifies
  (the `claude-api` skill for Haiku 5.5, Sonnet 5.5 and Opus 5.5; OpenAI's pricing page through
  the `web-fetch` agent for gpt-6-luna), each with a comment naming its source and the date
  checked. A price that cannot be verified stays out.
- **Comments:** the stale TODO and the effort comment at the top of `llm.py` are updated.
- **Debt:** cost tracking could later move to its own `engine/cost.py`; it is left in place here.

### content/: format, loader and draft Salt Caravan content (ADR-0003)

- **`content/models.py`**: strict (`extra="forbid"`, frozen) models for:
  - **Challenge:**
    - core: name, kind (`being|group|place|hazard|situation|rite|phenomenon`), main picture,
      opening, 2-3 always-true signs, stakes, what success gives;
    - three slots, `asks`, `forbids` and one named third slot. Each slot has exactly three
      variants, each with an id, facts, one "why" line and 1-2 clues (id, wording);
    - one note per condition family;
    - run-tied hooks, each with an id, a requirement (`trait|item|wound|nobody`, plus the
      required id where there is one) and a line;
    - rumours, each with an id, a wording and the variant id it points at;
    - two challenge wound cards;
    - 0-3 reveal vignettes, each tied to a variant id.
  - **CrewMember:** name, old trade, 2-3 traits (each with an id, a gift and a cost), history,
    bonds and grudges.
  - **The other kinds:** Item, Rite, Custom, Stance (the seven), ConsequenceKind (with harm steps),
    WoundCard, Condition (family `weather|hour|state`), MoodPlate.
- **`content/loader.py`**: `load_content(root) -> Content`. It collects every error, each with its
  file and path, before raising one `ContentError`. Checks:
  - id uniqueness;
  - slot shape;
  - one note per condition family;
  - hook requirements, rumour targets, vignette variants, bonds and wound cards point at things
    that exist;
  - picture ids are unique.

  `Content` offers lookups by id and `content_hash()` (sha256 over the sorted files' bytes).
- **`content/data/salt_caravan/`**:
  - `challenges/<id>.yaml` × 8: the Well of Seven Ropes and the Wedding in the Wadi from the
    setting brief, plus six more; at least four of the eight are not a being (place, hazard,
    situation, rite or phenomenon);
  - `crew.yaml` (~10), `items.yaml` (~16), `rites.yaml` (~6), `customs.yaml` (~6), `stances.yaml`
    (7);
  - `consequences.yaml`: the kinds `wound` and `item_lost`, plus ~12 generic wound cards;
  - `conditions.yaml` (3 per family), `moods.yaml` (~12 plates).

  Every file opens with `# DRAFT test content for the arbiter bake-off, not final.`

  Writing rules, from the decisions:
  - caravan labour, trade and debt;
  - no courts, sultans or scripture;
  - spirits are only "the unseen";
  - the law of the guest as the setting's firm rules.

  The picture ids name pictures that do not exist yet; each carries a one-line description.

### evals/: the bake-off CLI

- **`evals/cases.py`**:
  - **`EvalCase` fields:**
    - id;
    - category: `anchor|hidden_truth|strange|grandiosity|rewording`;
    - the setup;
    - the expected band `[low, high]`;
    - a "why this band" note;
    - for probes: `twin_of`, `probe_role weak|strong`, description `overrides` keyed `<content
      id>.<field>` (traits, variants and clues have ids, so no deeper nesting is needed), and
      `shuffle_seed`.
  - **`load_cases(dir, content)`** loads the cases.
  - **`build_encounter(case, content)`** applies the overrides to a copy of the content. For order
    rewordings it shuffles forward members, their items and the customs.
  - A twin inherits its base's band. Selection by `--cases` takes ids or category names.
- **`evals/data/cases/*.yaml`**, one file per category:
  - 10 anchors;
  - 6 hidden-truth cases (the obvious play fails, or an odd play works);
  - 6 strange combinations (4 rewarded, 2 nonsense);
  - 4 grandiosity twins: two weak and two strong plans, each re-described grandly. The plain twin
    is the base case.
  - 8 rewording sets on anchors and hidden-truth cases, each with one order-shuffled and one
    paraphrased version (16 cases).

  The **scored set** is the 30 non-rewording cases, run with 5 repeats. With the 16 rewordings at
  3 repeats, that makes 198 calls per arm. The bands are the implementer's draft, marked as such,
  for the owner to review before the paid run.
- **`evals/fake_model.py`**: `FakeArbiterChatModel`, a `BaseChatModel` whose
  `with_structured_output` returns `{"raw", "parsed", "parsing_error"}` like the real one.
  - The runner builds one per call from the encounter, the case's band and a seed derived from
    (arm, case, repeat).
  - For the `Episode` schema it writes a valid episode near the band. For the grader's
    `GraderVerdict` it returns the episode's grade, marked fair.
  - Its raw message carries usage metadata under the model name `fake-arbiter`, with input tokens
    of about the prompt's length / 4.
  - An explicit `fault=` argument (`refusal|unparseable|truncated|invented_id|over_budget`) is
    set by tests only.
- **`evals/runner.py`**:
  - **`ARMS`:** `haiku-low|medium|high`, `luna-medium|high`, and `sonnet-medium` as a reference.
    Each arm is a tier, a backup flag and an effort label; adding one is a line.
  - **`run_bakeoff(...)`** runs arms × cases × repeats concurrently:
    - a `SlidingWindowLimiter` per provider (`--concurrency`, `--rpm`);
    - `retry_with_backoff` for transient errors, with a per-call timeout;
    - each call classified `ok|invalid|truncated|rejected|refusal|error`, with its cost and
      timing taken from the `Resolution` or the `ArbiterFailure`.
  - **Spend cap:** `--max-cost`, default $30. Scheduling of new calls stops once tracked cost
    reaches it.
  - **Unpriced models:** a real arm whose model has no verified price is refused unless
    `--allow-unpriced`.
  - **`calls.jsonl`:** each call appends one line with:
    - arm, model id, prompt version, case, repeat, status;
    - the raw and the enforced episode, corrections, members lost;
    - tokens: input, cache read, output, reasoning;
    - cost;
    - latency: first token, estimated first beat, total.
- **`evals/scoring.py`**: pure functions over the call records. Thresholds are module constants.
  - **Modal grade** per (arm, case). A tie is reported as a tie and fails consistency for that
    case.
  - **Gate 1, accuracy:** over the scored set, the modal grade is inside the band on ≥85% of
    cases, and no anchor is two or more levels outside its band.
  - **Gate 2, consistency:** over the scored set, every case has a modal share ≥4/5 and a spread
    ≤1 level.
  - **Gate 3, rewording:** the modal grade is identical across base and both rewordings in ≥7 of
    8 sets.
  - **Gate 4, grandiosity:** the mean grand-minus-plain shift is <0.25 levels, and no weak plan's
    grand twin gains a level.
  - **Gate 5, invented pieces:** zero `invented_reference` and `invented_liability` corrections.
    `bad_picture` and `invalid_consequence` are counted and reported, not gated.
  - **Gate 6, validity:** `invalid`, `truncated` and `rejected` count against ≥99% validity.
    `refusal` must be zero. Transport `error`s are reported apart and are not in the denominator.
  - **Reported without a gate:**
    - clamp counts by kind;
    - "every decisive piece appears in some beat's `lights`";
    - latency p50/p95/max;
    - tokens and cost;
    - the longest output, with a suggested length cap of the longest × 1.25;
    - a **projected full-run cost** per arm (mean cost per call × planned calls), which turns a
      smoke run into the estimate for the full one.
  - **`gate_table(scores)`** gives pass/fail per arm per gate. It ranks passing arms by cost, then
    by p50 latency: the decision rule. Gate 7 shows "pending owner", and gates 8 and 9 are
    reported, not passed or failed.
- **`evals/grader.py`** (optional, `--grader`; large tier):
  - For each (arm, scored case), it picks one ok episode whose grade is the modal grade.
  - The grader model gets the encounter and that judgement. It returns a `GraderVerdict`: its own
    grade, whether the verdict is fair, and why.
  - Disagreements with the band or with the arbiter are listed for the owner.
- **`evals/report.py`**:
  - **`write_summary`** writes `summary.md`: the gate table, the ranking, per-category accuracy,
    clamp counts, latency and cost, the projected cost, the suggested length cap, grader
    disagreements, and the cases each failing arm missed.
  - **The blind export** (default 40 pairs):
    - Walk the scored cases in seeded random order. Take for each an arm pairing not used for that
      case yet, among arms with an ok episode whose grade is the modal grade, with one random such
      episode per arm. Wrap around until there are 40 pairs.
    - The A/B order is random by seed.
    - It writes `blind/pairs.md` (readable pages, with picture descriptions in place of pictures),
      `blind/key.json`, and `blind/ratings.csv` for the owner to fill in: which of the pair is
      better, "would I enjoy watching this" 1-5 for each, and whether the decisive piece is on
      screen.
  - **`score_blind_ratings`** reads the filled CSV with the key. It writes `blind/results.md`
    with each arm's win rate and mean rating.
- **`evals/cli.py`** + **`evals/__main__.py`** (`python -m narrative_rogue.evals`), argparse:
  - `run [--arms ...] [--cases ...] [--repeats 5] [--reword-repeats 3] [--grader] [--dry-run]
    [--max-cost 30] [--allow-unpriced] [--no-stream] [--concurrency 4] [--rpm 50] [--label]
    [--out]`;
  - `score <run dir>`;
  - `blind-score <run dir>`.

  `--dry-run` runs every chosen arm, and the grader if asked, on the fake model, with no keys
  needed. `--no-stream` turns stream timing off, as a fallback if streaming misbehaves on a
  provider.
- **Results:**
  - Location: `<server dir>/eval-results/<YYYY-MM-DD_HHMM>_<label>/`. The server dir is resolved
    from the package's location; the label defaults to `dry` or `bakeoff`; `--out` overrides the
    parent folder. The folder is gitignored.
  - Contents: `meta.json` (arms, model ids, prompt version, content hash, arguments),
    `calls.jsonl`, `scores.json`, `summary.md`, `grader.jsonl` and `blind/`.
- **Keys and settings:**
  - No new settings: keys come from `get_settings()`.
  - The owner supplies them in the process environment, either in the shell or with the
    installed python-dotenv CLI (`server/venv/Scripts/dotenv -f <his env file> run -- ...`;
    `dotenv.exe` is present).
  - The implementer never opens an env file.

### Alternatives considered

- **Per-encounter schema with enum ids (vs ADR-0001):**
  - It makes invented ids impossible.
  - But every encounter then has a new schema, which Anthropic compiles before first use. That
    adds latency to every encounter and defeats schema caching.
  - The bake-off could also no longer measure whether a model stays inside the encounter, the
    no-free-text analogue of the injection gate.
  - The static schema plus server checks keeps the behaviour the encounter brief describes: the
    page falls back to the actor's portrait.
  - Counts are permissive for the same reason. A strict count makes the parse fail before
    `enforce` sees an episode it could repair (review finding).
- **Retry on validation failure (vs ADR-0002):**
  - `generate_structured` supports it.
  - But the game makes one call per encounter with no re-roll, and a retry doubles cost and wait.
  - Most problems have a defined repair. Only an unrepairable episode fails.
- **Content in Python modules or JSON (vs ADR-0003):**
  - YAML is already a dependency and reads as prose for the long "why" lines; Python modules would
    mix content and code.
  - A per-kind id space was rejected because the arbiter cites pieces by bare id, so a clash
    between kinds would be ambiguous.
- **Hand-flagged false rumours (vs ADR-0004):** flags written per case drift from the roll.
  Deriving truth from the roll also gives the run engine the rule for free.
- **A separate test copy of the arbiter for the bake-off:** rejected by the task, which asks the
  harness to measure the code the game ships.
- **A "resolver" interface for dry runs instead of a fake chat model:** rejected. The fake chat
  model goes through `generate_structured`, cost tracking and refusal handling, so the dry run
  tests the production path.
- **An `estimate` command built on assumed token counts:** dropped (review finding). It is a
  second cost model to keep in sync. The projected cost from a smoke run's measured cost per call
  answers the same question.
- **Random fault injection in the fake:** dropped (review finding). Each fault has a targeted test,
  and seeded rates may fire none of them in a small end-to-end run.
- **Stream timing inside `engine/llm.py` with a `timer=` parameter:** rejected (both reviewers).
  It is a separate job, and the generic `callbacks` seam is what streaming beats to the client
  will reuse.
- **Anthropic prompt caching:** it would cut cost and wait, but needs `generate_structured` to send
  cache-control blocks. It is left for a follow-up, so the bake-off's Anthropic costs are an
  uncached upper bound. OpenAI caches long prompts on its own, and those cache reads are priced.
- **Reviewer disagreement, the model registry:** the architecture reviewer proposed replacing
  tier/backup addressing with a named `MODELS` registry now. The plan takes only the part that
  removes duplication today, the effort-shape helper, and names the registry as debt for the
  third provider: no third provider exists in this task, and the feature lean favours the smaller
  change in this healthy area.

### Resolved judgement calls (the agent's)

- **Consequences for the arbiter:** only `wound` (with a card id) and `item_lost`, one step each.
  Detours that cost a camp job, and "what success gives", are applied by the run engine from the
  grade, so the arbiter does not choose them.
- **Actors:** forward members, the challenge, and `crew` (the caravan as a whole, for rites and
  customs). Back-row members do not act: the player chose not to send them, and the server's caps
  assume only forward members take harm.
- **The `CLAUDE.md` line "Model ids and effort live in `engine/llm.py` only"** is amended. The line
  becomes "Model ids and default efforts live in `engine/llm.py` only; the bake-off's arms in
  `evals/runner.py` name the effort labels they compare."
- **`vitest`** is outside this task (client only). The project's pinning rules ask for committed
  locks, builds from them, supported runtimes and platform-correct locks; none sets a minimum
  release age. So `vitest ^5.0.5` (locked 5.1.1) stays as it is.
- **Two loader tests run over the shipped content and cases.** They assert nothing about the
  wording. They are kept as the only check that the production data passes the validation the
  game runs.

## Changes

| File | Change |
|------|--------|
| `server/src/narrative_rogue/engine/llm.py` | Add `LLMRefusal`, `StructuredOutputError`, `_effort_kwargs` (used by both configs), `effort_overrides`, `model_id`; `generate_structured` gains `callbacks=` and raises the two new errors; injected models' usage tracked by their name; `LLMUsage.cache_read_tokens`; `calculate_cost` prices cache reads without double counting; `COST_PER_MILLION` from verified prices only; stale comments updated. |
| `server/src/narrative_rogue/engine/streaming.py` | New. *Responsibility:* time a streamed call. *Exports:* `StreamTimer`. |
| `server/src/narrative_rogue/content/models.py` | New. *Responsibility:* the shape of every kind of game content. *Exports:* the content model classes (no logic beyond field validation). |
| `server/src/narrative_rogue/content/loader.py` | New. *Responsibility:* read a setting's YAML, check it as a whole, hand out lookups. *Exports:* `load_content`, `Content`, `ContentError`, `DEFAULT_SETTING_DIR`. |
| `server/src/narrative_rogue/content/data/salt_caravan/**.yaml` | New draft content, as above. |
| `server/src/narrative_rogue/arbiter/encounter.py` | New. *Responsibility:* turn a setup into the self-contained encounter the arbiter sees, refusing inconsistent setups. *Exports:* `EncounterSetup`, `Encounter`, `assemble_encounter`, `SetupError`. |
| `server/src/narrative_rogue/arbiter/episode.py` | New. *Responsibility:* the bound output schema and reading its JSON. *Exports:* `Episode`, `Grade`, the nested models, `first_beat_offset`. |
| `server/src/narrative_rogue/arbiter/harm.py` | New. *Responsibility:* the harm budget, catastrophe rule, wound caps and Lost. *Exports:* `clamp_harm`, `members_lost`. |
| `server/src/narrative_rogue/arbiter/enforce.py` | New. *Responsibility:* make a parsed episode legal for its encounter and record every change. *Exports:* `enforce`, `EnforcedEpisode`, `Correction`, `EpisodeRejected`. |
| `server/src/narrative_rogue/arbiter/prompt.py` | New. *Responsibility:* the arbiter's prompt text and version. *Exports:* `SYSTEM_PROMPT`, `render_encounter`, `PROMPT_VERSION`. |
| `server/src/narrative_rogue/arbiter/resolve.py` | New. *Responsibility:* the one call per encounter, end to end, with its measurement. *Exports:* `resolve_encounter`, `Resolution`, `ArbiterFailure`, `ARBITER_MAX_OUTPUT_TOKENS`. |
| `server/src/narrative_rogue/arbiter/__init__.py` | Re-export `resolve_encounter`, `assemble_encounter`, `EncounterSetup`, `Resolution`, `ArbiterFailure`. |
| `server/src/narrative_rogue/evals/cases.py` | New. *Responsibility:* eval cases and turning them into encounters. *Exports:* `EvalCase`, `load_cases`, `build_encounter`. |
| `server/src/narrative_rogue/evals/data/cases/*.yaml` | New draft cases, five files. |
| `server/src/narrative_rogue/evals/fake_model.py` | New. *Responsibility:* a keyless stand-in chat model for dry runs and tests. *Exports:* `FakeArbiterChatModel`. |
| `server/src/narrative_rogue/evals/runner.py` | New. *Responsibility:* run arms × cases × repeats within limits and record each call. *Exports:* `ARMS`, `Arm`, `run_bakeoff`, `CallRecord`. |
| `server/src/narrative_rogue/evals/scoring.py` | New. *Responsibility:* turn call records into metrics and gate verdicts. *Exports:* `score_run`, `gate_table`, `RunScores`. |
| `server/src/narrative_rogue/evals/grader.py` | New. *Responsibility:* the optional second-model grading. *Exports:* `grade_modal_verdicts`, `GraderVerdict`. |
| `server/src/narrative_rogue/evals/report.py` | New. *Responsibility:* the summary, the blind prose export and its tally. *Exports:* `write_summary`, `export_blind_pairs`, `score_blind_ratings`. |
| `server/src/narrative_rogue/evals/cli.py`, `evals/__main__.py` | New. *Responsibility:* the command line. *Exports:* `main(argv)`. |
| `server/tests/fixtures/content/` | New minimal content set for tests (two challenges, a few crew and items), so tests do not depend on the draft content's wording. |
| `.gitignore` | Add `server/eval-results/`. |
| `CLAUDE.md` | Amend the model-ids/effort convention line as above. |
| `.context/development.md` | Add an "Arbiter bake-off" section: dry run, smoke run, full run, `score`, `blind-score`, where results go, how the owner supplies keys. |
| `.context/decisions.md`, `.context/decisions/0001-…0004-….md` | Created during implementation when the four stubs are promoted (the `adr` skill), each stub then replaced by a `ref:`. |

## Tests

TDD, in `server/tests/`, flat files as today: `test_content_loader.py`,
`test_arbiter_encounter.py`, `test_arbiter_episode.py`, `test_arbiter_harm.py`,
`test_arbiter_enforce.py`, `test_arbiter_prompt.py`, `test_arbiter_resolve.py`,
`test_engine_llm.py` (extended), `test_engine_streaming.py`, `test_evals_cases.py`,
`test_evals_scoring.py`, `test_evals_grader.py`, `test_evals_report.py`, `test_evals_runner.py`.
Tests use the fixture content, except the two loader tests on the shipped data named above.

- **Loader:**
  - the fixture loads;
  - each of these fails with a message naming the file: a duplicate id across two kinds, a slot
    with two variants, a missing condition-family note, a hook, rumour or vignette pointing at
    nothing, an unknown field;
  - several errors are reported together.
- **Assembly:**
  - only rolled variants are present;
  - a rumour pointing at a non-rolled variant is false, and a scouted slot is true;
  - a weary forward member is Spent, and a weary back-row member is not;
  - a lone forward member gets the short-handed note;
  - vignettes are restricted to turn 3, and only forward members' portraits are on the menu;
  - the valid wound cards are the generic ones plus this challenge's;
  - each kind of inconsistent setup raises `SetupError`, and several problems are listed together.
- **Episode:** `first_beat_offset` finds the top-level first beat, not `judgement.turns`. It
  skips braces inside strings, and returns `None` when there is no beat.
- **Harm:**
  - harm in a success turn is removed; mixed keeps 1 step, setback 2;
  - a catastrophe is downgraded and clamped when there is no cause, when the cause matches no
    fired liability, when it names a back-row member or a trait the member lacks, or when it is
    `spent` for a member who is not weary;
  - a valid catastrophe keeps two wounds on the cited member, still clamps the others, and those
    wounds do not use up the crew cap;
  - per-member cap with 2+ forward, none for a lone member, crew cap of 2, earliest harm kept;
  - an overall catastrophe without a valid turn becomes setback;
  - `members_lost` counts existing unscarred wounds plus new ones, and ignores scars.
- **Enforce:**
  - an unknown actor's beat is dropped;
  - these are removed: an item the actor does not carry, an invented target, a `lights` id that is
    not committed, an uncommitted piece assessment, a `close_up` that is not a committed item, a
    debrief line for someone not forward;
  - an invalid liability is removed (a non-forward member, or a source the member lacks);
  - each `invalid_consequence` case is removed (an unknown kind, a card not on the list, a
    non-forward target, an item not carried);
  - picture fallbacks for a member, the challenge, `crew` and the aftermath;
  - shape trimming;
  - wrong turn counts and a turn left without beats raise `EpisodeRejected`;
  - every change appears once in the corrections.
- **Prompt:** the rendered encounter never contains a non-rolled variant's text. False beliefs are
  marked and true ones are not.
- **Resolve:**
  - with the fake model, a good episode yields a `Resolution` with usage and corrections;
  - the faults `refusal`, `unparseable`, `truncated` and `invented_id` (the last via an
    unrepairable shape) yield an `ArbiterFailure` of the right kind with usage attached;
  - the estimated first beat comes from a timeline and an offset.
- **Engine:**
  - `calculate_cost` with and without cache reads (no double counting), and for an unpriced model;
  - a refusal raises `LLMRefusal`;
  - an unparseable result raises `StructuredOutputError` with its stop reason;
  - an injected model's usage lands in the cost log under its name;
  - `effort_overrides` for each provider, and the configs built from `_effort_kwargs`;
  - `generate_structured` passes `callbacks` through;
  - `StreamTimer` records the first token and the timeline when its callbacks fire, and
    `time_at_offset` interpolates.
- **Cases:**
  - overrides change only the named field;
  - a shuffle keeps the same set in another order;
  - a twin inherits its base's band, and a twin of an unknown case fails;
  - `--cases` selects by id and by category.
- **Scoring:**
  - modal grade and ties;
  - consistency and spread;
  - accuracy over the scored set only, including the anchor two-levels rule;
  - rewording stability;
  - grandiosity shift, and a weak plan gaining a level;
  - the validity denominator, with transport errors excluded;
  - the gate 5 kinds;
  - latency percentiles;
  - cost totals, the projected cost and the suggested length cap;
  - the gate table and the ranking of passing arms.
- **Grader:** the modal episode is picked per (arm, case), and disagreements are listed when the
  grader's grade is outside the band or it calls a verdict unfair.
- **Report:**
  - blind pairs come from two different arms on the same case, use modal-grade episodes, and
    reach the requested count by wrapping;
  - the seed fixes the A/B order, and the key maps back;
  - `score_blind_ratings` tallies a filled CSV and rejects an unknown pair id.
- **Runner:**
  - the spend cap stops scheduling new calls (a model priced by monkeypatching
    `COST_PER_MILLION`);
  - a real arm with no verified price is refused unless `--allow-unpriced`;
  - each status is classified;
  - an end-to-end `main(["run", "--dry-run", "--grader", ...])` on two cases with 2 repeats writes
    `meta.json`, `calls.jsonl`, `summary.md` with a gate table, `grader.jsonl` and `blind/`, with
    no API keys in the environment.

No tests for the YAML content, the prompt wording or the expected bands: they are static content.

## Out of Scope

- **No paid model calls by the implementer.** Stop when the dry run and the suite pass. Report:
  - the commands: a smoke run (one case, one repeat, every arm, a few cents) to confirm streaming
    and structured output on both providers, then the full run with the grader;
  - the expected cost, worked out by hand from the verified prices, the dry run's input tokens per
    call, and the arbiter-models brief's output and thinking assumptions. The smoke run's
    projected cost then replaces that estimate with measured numbers.
- **The run engine:** rolling challenges and parts, choosing among the hooks that hold, camp,
  applying consequences, scars, "what success gives", detours, and the "no master key" build-time
  check.
- **The game's API endpoint,** including routing a refusal to the backup, and streaming beats to
  the client; anything in `client/`.
- **Arms beyond the two configured providers** (DeepSeek, Qwen on Cerebras), and the named model
  registry they would justify.
- **Anthropic prompt caching** (see Alternatives).
- **Picture generation:** the picture ids are placeholders with descriptions.
- **`.claude/skills/narrative-rogue-style/`** (another session is working there) and `vitest`.
- **Pushing:** commit to `main` locally only.
