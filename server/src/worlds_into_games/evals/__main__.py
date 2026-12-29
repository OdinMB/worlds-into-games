"""`python -m worlds_into_games.evals`: the bake-off's command line (`evals.cli`), logging at INFO
so a paid run shows each call and its cost as it finishes."""

from worlds_into_games.evals.cli import main
from worlds_into_games.logging import setup_logging

setup_logging("INFO")
raise SystemExit(main())
