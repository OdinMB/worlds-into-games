"""When the owner is alerted, and in what words: `decide` alone, on a kind's row and a time."""

from datetime import UTC, datetime, timedelta
from string import Formatter

import pytest

from worlds_into_games.alerts.kinds import (
    RUNS_PUSHED_A_DAY,
    TEMPLATES,
    AlertKind,
    Push,
    Tally,
    decide,
)

NOW = datetime(2026, 12, 28, 9, 30, tzinfo=UTC)
JUST_NOW = NOW - timedelta(minutes=1)


def runs_before(total: int, *, today: int = 0, pushes: int = 0, pushed_at: datetime | None = None):
    """The row of played runs after `total` of them, `today` of which today."""
    return Tally(total=total, day=NOW.date(), today=today, pushes=pushes, pushed_at=pushed_at)


def pushed(kind: AlertKind, tally: Tally, now: datetime = NOW) -> Push | None:
    return decide(kind, tally, now)[1]


def test_the_first_ten_runs_ping_one_by_one():
    tally = Tally()
    for number in range(1, 11):
        tally, push = decide(AlertKind.run_played, tally, NOW)
        assert push is not None
        assert (push.title, push.message) == ("Someone is playing", f"{number} so far")
        assert push.priority == 2
        assert push.sequence_id is None
    assert (tally.total, tally.today, tally.pushes, tally.pushed_at) == (10, 10, 10, NOW)


def test_later_runs_are_counted_in_one_message_an_hour_that_replaces_itself_all_day():
    assert pushed(AlertKind.run_played, runs_before(10, pushed_at=JUST_NOW)) is None
    an_hour_ago = NOW - timedelta(hours=1)
    before = runs_before(141, today=6, pushes=3, pushed_at=an_hour_ago)
    after, push = decide(AlertKind.run_played, before, NOW)
    assert push is not None
    assert (push.title, push.message, push.priority) == ("Runs played today: 7", "142 in all", 1)
    assert (after.pushes, after.pushed_at) == (4, NOW)
    evening = NOW + timedelta(hours=9)
    later = pushed(AlertKind.run_played, after, evening)
    tomorrow = pushed(AlertKind.run_played, after, NOW + timedelta(days=1))
    assert later is not None and tomorrow is not None
    assert push.sequence_id == later.sequence_id != tomorrow.sequence_id


@pytest.mark.parametrize("total", [25, 50, 100, 250, 500, 1_000, 2_500, 5_000, 10_000])
def test_a_round_total_pings_at_once(total: int):
    push = pushed(AlertKind.run_played, runs_before(total - 1, pushed_at=JUST_NOW))
    assert push is not None
    assert (push.message, push.priority) == (f"{total:,} so far", 2)
    assert pushed(AlertKind.run_played, runs_before(total, pushed_at=JUST_NOW)) is None


def test_a_new_utc_day_counts_from_one_again():
    tally, _ = decide(AlertKind.run_played, runs_before(40, today=9, pushes=5), NOW)
    midnight = datetime(2026, 12, 29, tzinfo=UTC)
    tally, push = decide(AlertKind.run_played, tally, midnight)
    assert (tally.total, tally.day, tally.today, tally.pushes) == (42, midnight.date(), 1, 1)
    assert push is not None and push.title == "Runs played today: 1"


def test_a_flood_of_runs_pushes_no_more_than_the_days_share():
    """5,000 runs in one day, so that hours and round totals both come by."""
    tally, pushes = Tally(), 0
    start = datetime(2026, 12, 28, tzinfo=UTC)
    for number in range(5_000):
        tally, push = decide(AlertKind.run_played, tally, start + timedelta(seconds=17 * number))
        pushes += push is not None
    assert tally.total == 5_000
    assert pushes == tally.pushes == RUNS_PUSHED_A_DAY == 24


def test_a_round_total_past_the_days_share_is_not_pushed():
    used_up = runs_before(24, today=24, pushes=RUNS_PUSHED_A_DAY, pushed_at=JUST_NOW)
    after, push = decide(AlertKind.run_played, used_up, NOW)
    assert push is None
    assert (after.total, after.today, after.pushed_at) == (25, 25, JUST_NOW)


def test_stories_alert_from_the_second_in_a_row_that_fails():
    tally, push = decide(AlertKind.stories_failing, Tally(), NOW)
    assert push is None
    tally, push = decide(AlertKind.stories_failing, tally, NOW)
    assert push is not None
    assert push.title == "Stories keep failing"
    assert push.message == "The last 2 could not be told. The server's log says why."
    assert push.priority == 2


@pytest.mark.parametrize(
    ("kind", "before"),
    [(AlertKind.stories_failing, 5), (AlertKind.runs_full, 0)],
)
def test_a_trouble_that_lasts_alerts_once_in_24_hours(kind: AlertKind, before: int):
    a_day = timedelta(hours=24)
    fresh = Tally(total=before, day=NOW.date(), pushed_at=NOW - a_day + timedelta(seconds=1))
    assert pushed(kind, fresh) is None
    assert pushed(kind, Tally(total=before, day=NOW.date(), pushed_at=NOW - a_day)) is not None
    assert pushed(kind, Tally(total=before)) is not None


def test_a_full_store_says_that_new_runs_are_turned_away():
    push = pushed(AlertKind.runs_full, Tally())
    assert push is not None
    assert push.title == "The game is full"
    assert push.message == "New runs are turned away until old ones are deleted."
    assert push.priority == 2


def test_a_push_can_say_nothing_but_its_words_and_a_count():
    """What a run holds, an id or an error could only reach the phone through a template's field."""
    fields = {
        field
        for template in TEMPLATES
        for text in (template.title, template.message)
        for _, field, _, _ in Formatter().parse(text)
        if field is not None
    }
    assert fields == {"total", "today"}
    assert all(template.priority <= 2 for template in TEMPLATES)
