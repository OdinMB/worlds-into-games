"""The run engine: rolling a run, the resting places on the road (their actions and recon's
draw), exchanging items, turning a Set out into an encounter, telling it with the owner's retry
rule, applying its outcome and opening the next resting place, and keeping runs, in files or in
Postgres.

It uses only what `worlds_into_games.arbiter` exports, never the arbiter's modules' internals, and
the arbiter knows nothing of runs (ADR-0017).
"""
