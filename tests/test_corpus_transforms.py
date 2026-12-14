"""Transforms on every corpus program: design 6."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from ncmacro.lexer import TokenKind, tokenize
from ncmacro.profile import load_profile

from gcode_proveout.transforms import (
    Refused,
    Renumbered,
    number_all,
    remove_labels,
    remove_whitespace,
    renumber,
)

from .corpus import REFS, CorpusFile, corpus_files

PROFILE = load_profile("haas_ngc_mill")
FILES = corpus_files()
PARSING = [f for f in FILES if f.parses(PROFILE)]


def test_corpus_is_available_or_reported() -> None:
    if not FILES:
        pytest.skip("corpus not found: set NCMACRO_CORPUS to a Mill-squaring-macros clone")
    assert {f.version for f in FILES} == set(REFS), "fetch both production and master"
    assert len(PARSING) >= 10


@pytest.mark.parametrize("corpus", PARSING, ids=lambda f: f.id)
def test_whitespace_removal_keeps_every_token(corpus: CorpusFile) -> None:
    result = remove_whitespace(corpus.text, PROFILE)
    assert isinstance(result, str)
    before = [(t.kind, t.text) for t in tokenize(corpus.text, PROFILE)]
    after = [(t.kind, t.text) for t in tokenize(result, PROFILE)]
    assert after == before
    assert all(t.ws == "" for t in tokenize(result, PROFILE) if t.kind is not TokenKind.EOF)
    assert remove_whitespace(result, PROFILE) == result


@pytest.mark.skipif(not PARSING, reason="corpus not found")
@given(data=st.data())
@settings(max_examples=60, deadline=None)
def test_whitespace_removal_ignores_how_the_input_was_spaced(data: st.DataObject) -> None:
    corpus = data.draw(st.sampled_from(PARSING))
    tokens = tokenize(corpus.text, PROFILE)
    blanks = st.text(alphabet=" \t", max_size=3)
    respaced = "".join(
        (t.ws if t.kind is TokenKind.EOF else data.draw(blanks)) + t.text for t in tokens
    )
    assert remove_whitespace(respaced, PROFILE) == remove_whitespace(corpus.text, PROFILE)


@pytest.mark.parametrize("corpus", PARSING, ids=lambda f: f.id)
def test_renumbering_is_proven_or_refused_and_stable(corpus: CorpusFile) -> None:
    first = renumber(corpus.text, PROFILE, start=1000, step=5)
    if isinstance(first, Refused):
        assert first.reason.endswith("no edit made")
        return
    second = renumber(first.text, PROFILE, start=1000, step=5)
    assert isinstance(second, Renumbered)
    assert second.text == first.text
    back = renumber(first.text, PROFILE, start=10, step=10)
    assert isinstance(back, Renumbered)
    assert back.text == renumber(corpus.text, PROFILE).text  # type: ignore[union-attr]


@pytest.mark.parametrize("corpus", PARSING, ids=lambda f: f.id)
def test_numbering_every_line_then_removing_unused_labels_is_a_round_trip(
    corpus: CorpusFile,
) -> None:
    numbered = number_all(corpus.text, PROFILE, start=1, step=1)
    removed = remove_labels(corpus.text, PROFILE)
    if isinstance(numbered, Refused) or isinstance(removed, Refused):
        assert isinstance(numbered, Refused)
        assert isinstance(removed, Refused)
        return
    again = remove_labels(numbered.text, PROFILE)
    assert isinstance(again, Renumbered)
    first, second = renumber(again.text, PROFILE), renumber(removed.text, PROFILE)
    assert isinstance(first, Renumbered)
    assert isinstance(second, Renumbered)
    assert first.text == second.text
