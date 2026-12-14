"""Program info on the corpus: never raises, and macros full of variables show their gaps."""

import pytest
from ncmacro.profile import load_profile

from gcode_proveout.info import analyze

from .corpus import CorpusFile, corpus_files

PROFILE = load_profile("haas_ngc_mill")
FILES = corpus_files()


@pytest.mark.parametrize("corpus", FILES, ids=lambda f: f.id)
def test_info_is_complete_data_or_a_parse_error(corpus: CorpusFile) -> None:
    info = analyze(corpus.text, PROFILE)
    if not corpus.parses(PROFILE):
        assert info.error is not None
        return
    assert info.error is None
    for extent in info.extents:
        assert extent.low <= extent.high
    if info.extents:
        assert info.gaps, "a report with positions always has the first-move gap"
