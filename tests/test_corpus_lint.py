"""Lint on the corpus: the owner's macros use only codes and variables the profile knows."""

import pytest
from ncmacro.profile import load_profile

from gcode_proveout.lint import check

from .corpus import CorpusFile, corpus_files

PROFILE = load_profile("haas_ngc_mill")
FILES = corpus_files()


@pytest.mark.parametrize("corpus", FILES, ids=lambda f: f.id)
def test_corpus_lints_clean_or_shows_its_one_syntax_error(corpus: CorpusFile) -> None:
    found = check(corpus.text, PROFILE)
    if corpus.parses(PROFILE):
        assert found == []
    else:
        assert [d.rule for d in found] == ["syntax"]
