"""The promises a simulated road checks of the resting places, read off run views as a player
sees them."""

import promises

ACTIONS = [
    {"id": "barter", "cost": 1, "effect": {"kind": "trade", "gains": ["g1", "g2"]}},
    {"id": "listen", "cost": 0, "effect": {"kind": "recon", "reveals": "clue", "ahead": 2}},
    {"id": "salve", "cost": 1, "effect": {"kind": "tend", "scope": "one"}},
    {"id": "sit", "cost": 1, "effect": {"kind": "learn", "teaches": ["c1"]}},
]


def _view(*, taken: tuple[str, ...] = (), up: int = 0, clues: int = 0, ahead_up: int = 0,
          ahead_clues: int = 0) -> dict:
    """A run view at a resting place with the given actions taken, and so many parts face-up
    and clues heard of the threshold ahead and of one later threshold."""
    def found(face_up: int, heard: int) -> dict:
        return {"face_up": [{"slot": "asks"}] * face_up,
                "clues": [{"wording": f"clue {i}", "place": "p"} for i in range(heard)]}

    return {
        "next": found(up, clues),
        "ahead": [{"index": 4, **found(ahead_up, ahead_clues)}] if ahead_up or ahead_clues else [],
        "rest": {"actions": [{**a, "taken": a["id"] in taken} for a in ACTIONS],
                 "actions_left": 3 - len(taken), "closed": False},
    }


def _acting(action: str, paid: str | None = None) -> tuple[str, dict]:
    return "rest/action", {"action": action, "paid": paid}


def test_actions_that_keep_their_promises_show_no_problem() -> None:
    recon = _acting("listen")
    assert promises.action_problems(recon, _view(), _view(taken=("listen",), clues=1)) == []
    assert promises.action_problems(recon, _view(), _view(taken=("listen",), ahead_up=1)) == []
    trade = _acting("barter", "s1")
    assert promises.action_problems(trade, _view(taken=("salve",)),
                                    _view(taken=("salve", "barter"))) == []
    exchange = ("exchange", {"member": "b", "item": None})
    assert promises.action_problems(exchange, _view(), _view()) == []


def test_a_recon_that_revealed_nothing_new_is_flagged() -> None:
    before = _view(clues=1, ahead_up=1)
    assert promises.action_problems(_acting("listen"), before,
                                    _view(taken=("listen",), clues=1, ahead_up=1))


def test_a_visit_with_more_than_three_actions_is_flagged() -> None:
    before = _view(taken=("listen", "salve", "sit"))
    after = _view(taken=("listen", "salve", "sit", "barter"))
    assert promises.action_problems(_acting("barter", "s1"), before, after)
