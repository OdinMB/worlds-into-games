"""The client's types are kept by hand (`client/src/api/types.ts`). The sample answers its type
check holds them to, `client/src/testing/serverSamples.ts`, are what the server answers today, and
show every case its answers have: so a field renamed, dropped, added or made nullable, or a new
value or kind, fails here first, and once the file is written again fails the client's type check
until its types say the same."""

from pathlib import Path

import pytest

from tests.api_samples import played
from tests.sample_file import Samples
from worlds_into_games.settings import DEFAULT_WORLDS_DIR

SAMPLES = DEFAULT_WORLDS_DIR.parent / "client" / "src" / "testing" / "serverSamples.ts"
REWRITE = "server/venv/Scripts/pytest server/tests/test_api_samples.py --write-samples"

# The view allows it, but a run always records what was learned.
NEVER_SENT = {"LearnLineView.learned: null"}
# The client reads why a story was not told as any text, so its kinds need no sample each.
ANY_TEXT = "UntoldView.failure: "


@pytest.fixture
async def samples(tmp_path: Path) -> Samples:
    return await played(tmp_path)


async def test_the_clients_samples_are_what_the_server_answers_today(
    samples: Samples, request: pytest.FixtureRequest
):
    today = samples.typescript().encode("utf-8")
    if request.config.getoption("--write-samples"):
        SAMPLES.write_bytes(today)
    assert SAMPLES.is_file(), f"write it with: {REWRITE}"
    assert SAMPLES.read_bytes() == today, (
        f"{SAMPLES.name} is behind the server. Write it with: {REWRITE}, then run "
        "`npm run client:typecheck` and change client/src/api/types.ts where it fails"
    )


async def test_the_samples_show_every_case_an_answer_has(samples: Samples):
    missing = {case for case in samples.missing() if not case.startswith(ANY_TEXT)}
    assert missing == NEVER_SENT
