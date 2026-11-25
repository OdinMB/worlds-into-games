"""The run engine: rolling a run, turning a Set out into an encounter, telling it with the
owner's retry rule, applying its outcome, and keeping runs on disk.

It uses only what `narrative_rogue.arbiter` exports, never the arbiter's modules' internals, and
the arbiter knows nothing of runs (ADR-0017).
"""
