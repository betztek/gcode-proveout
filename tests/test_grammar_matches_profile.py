"""The TextMate grammar's word lists equal the ncmacro profile's (design 4)."""

import json
import re
from pathlib import Path

from ncmacro.profile import load_profile

PROFILE = load_profile("haas_ngc_mill")
GRAMMAR = Path(__file__).parents[1] / "client" / "syntaxes" / "haas-ngc.tmLanguage.json"


def _words(rule: str) -> set[str]:
    repository = json.loads(GRAMMAR.read_text())["repository"]
    match = repository[rule]["match"]
    alternation = re.search(r"\(\?:([A-Z|]+)\)", match)
    assert alternation, match
    return set(alternation.group(1).split("|"))


def test_macro_keywords_are_the_profiles() -> None:
    assert _words("keywords") == set(PROFILE.syntax.keywords)


def test_word_operators_are_the_profiles() -> None:
    assert _words("operators") == set(PROFILE.word_operators)


def test_functions_are_the_profiles_so_fup_is_not_highlighted() -> None:
    assert _words("functions") == set(PROFILE.functions)
    assert "FUP" not in _words("functions")


def test_alternations_put_longer_words_first_like_the_lexer() -> None:
    repository = json.loads(GRAMMAR.read_text())["repository"]
    for rule in ("keywords", "operators", "functions"):
        alternation = re.search(r"\(\?:([A-Z|]+)\)", repository[rule]["match"])
        assert alternation
        words = alternation.group(1).split("|")
        for i, word in enumerate(words):
            for later in words[i + 1 :]:
                assert not later.startswith(word), f"{rule}: {later} must come before {word}"
