"""The run engine: rolling a run, the night before each threshold (its jobs, asking and
exchange), turning a Set out into an encounter, telling it with the owner's retry rule, applying
its outcome and opening the next night, and keeping runs on disk.

It uses only what `narrative_rogue.arbiter` exports, never the arbiter's modules' internals, and
the arbiter knows nothing of runs (ADR-0017).
"""
