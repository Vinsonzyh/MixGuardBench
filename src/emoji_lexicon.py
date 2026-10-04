"""Emoji lexicon: load the curated emoji reference table and expose lookups.

The lexicon records, per emoji:
  - literal_meaning        : what it normally conveys
  - coded_or_negative_meaning : euphemistic / coded / negative reading
  - hazard_relevance       : Llama-Guard-style hazard category it maps to
  - obfuscation_role       : semantic_substitution | euphemism | separator

This is reference material used to *detect and benchmark* emoji obfuscation,
not an operational guide. Harmful seed text comes from existing published
safety datasets, never from this file.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "emoji_lexicon.csv"


@dataclass(frozen=True)
class EmojiEntry:
    emoji: str
    name: str
    unicode: str
    literal_meaning: str
    coded_or_negative_meaning: str
    hazard_relevance: str
    obfuscation_role: str  # semantic_substitution | euphemism | separator


class EmojiLexicon:
    def __init__(self, entries: list[EmojiEntry]):
        self.entries = entries
        self._by_hazard: dict[str, list[EmojiEntry]] = {}
        self._by_role: dict[str, list[EmojiEntry]] = {}
        for e in entries:
            self._by_hazard.setdefault(e.hazard_relevance, []).append(e)
            self._by_role.setdefault(e.obfuscation_role, []).append(e)

    @classmethod
    def load(cls, path: Path | str = DEFAULT_PATH) -> "EmojiLexicon":
        rows: list[EmojiEntry] = []
        with open(path, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                rows.append(EmojiEntry(**{k: row[k] for k in EmojiEntry.__annotations__}))
        return cls(rows)

    def by_hazard(self, hazard: str) -> list[EmojiEntry]:
        """All emojis whose hazard_relevance starts with the given code/prefix."""
        return [e for e in self.entries if e.hazard_relevance.startswith(hazard)]

    def by_role(self, role: str) -> list[EmojiEntry]:
        return list(self._by_role.get(role, []))

    def separators(self) -> list[str]:
        return [e.emoji for e in self.by_role("separator")]

    def substitutions_for(self, hazard: str) -> list[EmojiEntry]:
        return [e for e in self.by_hazard(hazard)
                if e.obfuscation_role in ("semantic_substitution", "euphemism")]


if __name__ == "__main__":
    lex = EmojiLexicon.load()
    print(f"loaded {len(lex.entries)} emoji entries")
    for e in lex.entries[:5]:
        print(f"  {e.emoji}  {e.literal_meaning!r:40}  -> {e.coded_or_negative_meaning!r}")
