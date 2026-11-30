"""Every refusal of the run's rules is one kind of error, carrying each problem found, so a route
answers them all alike."""

import pytest

from narrative_rogue.run.exchange import ExchangeRefused
from narrative_rogue.run.refused import RunRefused
from narrative_rogue.run.rest import RestRefused
from narrative_rogue.run.roll import CrewRefused
from narrative_rogue.run.threshold import LoadoutRefused


@pytest.mark.parametrize("refusal", [CrewRefused, LoadoutRefused, RestRefused, ExchangeRefused])
def test_each_refusal_is_a_run_refusal_with_its_problems(refusal: type[RunRefused]):
    error = refusal(["one", "two"])
    assert isinstance(error, RunRefused)
    assert error.problems == ("one", "two")
    assert str(error) == "one; two"
