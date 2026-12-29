"""What the run's rules raise when they refuse a request: every problem found, for the player to
read. Each rule has its own kind (`CrewRefused`, `LoadoutRefused`, `RestRefused`,
`ExchangeRefused`); a caller that answers them alike catches this one."""

from collections.abc import Sequence

__all__ = ["RunRefused"]


class RunRefused(Exception):
    """A request the run's rules refuse, with every problem found."""

    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        super().__init__("; ".join(self.problems))
