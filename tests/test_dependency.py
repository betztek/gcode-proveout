"""The server builds on ncmacro: its profile and ledger must load from the pinned commit."""

from ncmacro.ledger import load_ledger
from ncmacro.profile import load_profile


def test_haas_profile_loads() -> None:
    profile = load_profile("haas_ngc_mill")
    assert 6 in profile.mcodes


def test_ledger_has_the_behaviors_the_extension_cites() -> None:
    ledger = load_ledger("haas_ngc_mill")
    for behavior in (
        "block.one_m_code",
        "g65.implied_decimal",
        "word.implied_decimal",
        "goto.missing",
        "goto.search_order",
        "lex.no_space_keywords",
        "comment.first_close",
    ):
        assert ledger[behavior].status in {"verified", "assumed"}
