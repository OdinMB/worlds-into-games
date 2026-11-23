"""`python -m narrative_rogue.evals`: the bake-off's command line (`evals.cli`), logging at INFO so
a paid run shows each call and its cost as it finishes."""

from narrative_rogue.evals.cli import main
from narrative_rogue.logging import setup_logging

setup_logging("INFO")
raise SystemExit(main())
