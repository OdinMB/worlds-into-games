"""How a world's book looks and speaks (`book.yaml`): every field has a neutral default, and what
the file says is refused, naming the place, where the client could not use it."""

from typing import get_args

import pytest

from tests.run_support import shipped_content
from worlds_into_games.content.book import Book, ColourName, read_book
from worlds_into_games.content.problems import Problem


def read(text: str | None, name: str = "long_weekend") -> tuple[Book | None, list[Problem]]:
    problems: list[Problem] = []
    files = {} if text is None else {"book.yaml": text.encode()}
    return read_book(name, files, problems), problems


def book(text: str | None, name: str = "long_weekend") -> Book:
    found, problems = read(text, name)
    assert problems == []
    assert found is not None
    return found


def test_a_world_without_the_file_has_a_whole_book_titled_after_its_folder():
    plain = book(None)
    assert plain.title == "Long Weekend"
    assert plain.words.place_lost
    assert plain.host is None
    assert plain.colours == {}
    assert plain.loops.road.seconds is None


def test_what_the_file_leaves_out_keeps_its_default():
    ours = book('title: The Job\nwords: {here: You lie low here}\ncolours: {sand: "#AABBCC"}\n')
    assert ours.title == "The Job"
    assert ours.words.here == "You lie low here"
    assert ours.words.go_on == book(None).words.go_on
    assert ours.colours == {"sand": "#aabbcc"}


def test_without_a_look_the_book_is_paper_in_the_worlds_own_colours_alone():
    assert (book(None).look, book(None).palette) == ("paper", {})
    assert book('colours: {sand: "#aabbcc"}\n').palette == {"sand": "#aabbcc"}


def test_the_poster_brings_all_ten_colours_and_the_worlds_own_win_over_them():
    poster = book("look: poster\n").palette
    assert set(poster) == set(get_args(ColourName))
    ours = book('look: poster\ncolours: {sand: "#aabbcc"}\n').palette
    assert ours == {**poster, "sand": "#aabbcc"}


def test_a_look_there_is_not_is_refused_naming_those_there_are():
    _, problems = read("look: postr\n")
    (problem,) = problems
    assert problem.path == "look"
    assert "paper" in problem.message and "poster" in problem.message


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("# title: The Job\n", id="all-commented-out"),
        pytest.param(
            "title:\nlook:\nwords:\ncolours:\nloops:\nhost:\n", id="every-section-emptied"
        ),
        pytest.param("words:\n  here:\nloops:\n  road:\n", id="emptied-inside-a-section"),
    ],
)
def test_a_key_with_nothing_after_it_counts_as_left_out(text: str):
    assert book(text) == book(None)


def test_a_long_text_may_run_over_several_lines_of_the_file():
    assert book("description: >-\n  Take the money\n  and run.\n").description == (
        "Take the money and run."
    )


@pytest.mark.parametrize(
    ("text", "path"),
    [
        pytest.param("motto: Run.\n", "motto", id="unknown-field"),
        pytest.param("words: {motto: Run.}\n", "words.motto", id="unknown-word"),
        pytest.param("words: {here: ''}\n", "words.here", id="empty-word"),
        pytest.param('words: {here: "You\\nhere"}\n', "words.here", id="word-on-two-lines"),
        pytest.param("colours: {teal: '#00ffff'}\n", "colours.teal", id="unknown-colour"),
        pytest.param("colours: {sand: beige}\n", "colours.sand", id="colour-by-name"),
        pytest.param("colours: {sand: '#abc'}\n", "colours.sand", id="short-colour"),
        pytest.param("host: https://example.org/\n", "host", id="host-with-its-scheme"),
        pytest.param("source_url: javascript:alert(1)\n", "source_url", id="address-of-no-page"),
        pytest.param("loops: {road: {seconds: 0}}\n", "loops.road.seconds", id="loop-of-no-length"),
        pytest.param("loops: {battle: {seconds: 9}}\n", "loops.battle", id="unknown-loop"),
        pytest.param("- title\n", "", id="a-list"),
    ],
)
def test_what_the_client_could_not_use_is_refused_naming_the_place(text: str, path: str):
    found, problems = read(text)
    assert found is None
    # A mapping's bad key is reported at the key, so only where it starts is held.
    assert problems and all(problem.file == "book.yaml" for problem in problems)
    assert {problem.path.removesuffix(".[key]") for problem in problems} == {path}


def test_a_colour_without_quotes_says_that_yaml_reads_it_as_a_comment():
    _, problems = read("colours:\n  sand: #efddbc\n")
    (problem,) = problems
    assert problem.path == "colours.sand"
    assert "quotes" in problem.message


@pytest.mark.parametrize(
    ("word", "sentence"),
    [
        ("failed", "Too few are left after {place}."),
        ("arrived_member", "{name} is out."),
        ("failed_member", "{name} is still in."),
        # A sentence may leave its placeholder out.
        ("failed", "It ends here."),
    ],
)
def test_a_sentence_may_use_the_placeholder_it_takes(word: str, sentence: str):
    assert getattr(book(f"words: {{{word}: '{sentence}'}}\n").words, word) == sentence


@pytest.mark.parametrize(
    ("word", "sentence", "takes"),
    [
        ("failed", "{name} is caught.", "{place}"),
        ("arrived_member", "{name} is out of {place}.", "{name}"),
        ("failed_member", "{nmae} is in.", "{name}"),
        ("failed_member", "{name is in.", "{name}"),
        ("here", "You are at {place}", "none"),
    ],
)
def test_a_placeholder_a_sentence_does_not_take_is_refused_naming_what_it_takes(
    word: str, sentence: str, takes: str
):
    _, problems = read(f"words: {{{word}: '{sentence}'}}\n")
    (problem,) = problems
    assert problem.path == f"words.{word}"
    assert takes in problem.message


def test_salt_caravan_has_a_sentence_of_its_own_wherever_the_default_would_show():
    # A sentence left out of its file would change what its players read, and no error would say so.
    ours, default = shipped_content().setting.book.words, book(None).words
    same = {key for key, text in ours.model_dump().items() if text == getattr(default, key)}
    assert same == set()
