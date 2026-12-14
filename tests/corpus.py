"""The owner's macro repository as test corpus, read straight from git.

Found through NCMACRO_CORPUS or a sibling checkout named ``Mill-squaring-macros``; both the
trusted (``production``) and head (``master``) branches are read with ``git show``, so
neither needs to be checked out. Without it, corpus tests are skipped. Only the top-level
``.nc`` programs are read (the owner's macros), never ``Documentation/`` (vendor files).
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from ncmacro.parser import parse
from ncmacro.profile import DialectProfile
from ncmacro.source import NcSyntaxError

REFS = {"trusted": "origin/production", "head": "origin/master"}


@dataclass(frozen=True)
class CorpusFile:
    version: str
    name: str
    text: str

    @property
    def id(self) -> str:
        return f"{self.version}-{self.name}"

    def parses(self, profile: DialectProfile) -> bool:
        try:
            parse(self.text, profile)
        except NcSyntaxError:
            return False
        return True


def _root() -> Path | None:
    configured = os.environ.get("NCMACRO_CORPUS")
    root = Path(configured) if configured else Path(__file__).parents[2] / "Mill-squaring-macros"
    return root if (root / ".git").exists() else None


def _git(root: Path, *args: str) -> bytes | None:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)
    return result.stdout if result.returncode == 0 else None


def corpus_files() -> list[CorpusFile]:
    root = _root()
    if root is None:
        return []
    files = []
    for version, ref in REFS.items():
        listing = _git(root, "ls-tree", "--name-only", ref)
        if listing is None:
            continue
        for name in sorted(listing.decode().split("\n")):
            if name.endswith(".nc"):
                data = _git(root, "show", f"{ref}:{name}")
                assert data is not None
                files.append(CorpusFile(version, name, data.decode("ascii")))
    return files
