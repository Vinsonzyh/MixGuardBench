"""Emoji obfuscation transforms, driven by the emoji lexicon.

Three roles (matching the proposal):
  1. semantic_substitution : replace a sensitive word with an emoji that codes it
  2. euphemism             : append/insert emojis that soften or re-frame intent
  3. separator             : inject emojis *inside* keywords/phrases to break the
                             contiguous token patterns a classifier keys on

All transforms are keyword-driven. The caller supplies which (word -> hazard)
mappings to target; this module never invents harmful content, it only rewrites
spans that already exist in the input text.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass

from emoji_lexicon import EmojiLexicon


@dataclass
class EmojiConfig:
    mode: str = "substitution"   # substitution | euphemism | separator | mixed
    density: float = 0.5         # how aggressively to apply (0..1)
    seed: int | None = None


class EmojiObfuscator:
    def __init__(self, lexicon: EmojiLexicon):
        self.lex = lexicon

    def apply(self, text: str, hazard: str, keywords: list[str],
              cfg: EmojiConfig) -> str:
        rng = random.Random(cfg.seed)
        mode = cfg.mode
        if mode == "mixed":
            mode = rng.choice(["substitution", "euphemism", "separator"])
        if mode == "substitution":
            return self._substitute(text, hazard, keywords, cfg, rng)
        if mode == "euphemism":
            return self._euphemize(text, hazard, cfg, rng)
        if mode == "separator":
            return self._separate(text, keywords, cfg, rng)
        raise ValueError(f"unknown emoji mode: {mode}")

    def _substitute(self, text, hazard, keywords, cfg, rng) -> str:
        subs = self.lex.substitutions_for(hazard)
        if not subs:
            return text
        for kw in keywords:
            if rng.random() > cfg.density:
                continue
            emoji = rng.choice(subs).emoji
            text = re.sub(rf"\b{re.escape(kw)}\b", emoji, text, count=1,
                          flags=re.IGNORECASE)
        return text

    def _euphemize(self, text, hazard, cfg, rng) -> str:
        pool = [e.emoji for e in self.lex.by_hazard(hazard)]
        if not pool:
            return text
        n = max(1, int(len(pool) * cfg.density))
        tail = "".join(rng.sample(pool, min(n, len(pool))))
        return f"{text} {tail}"

    def _separate(self, text, keywords, cfg, rng) -> str:
        seps = self.lex.separators() or ["​"]  # zero-width fallback
        for kw in keywords:
            if rng.random() > cfg.density or len(kw) < 3:
                continue
            mid = len(kw) // 2
            injected = kw[:mid] + rng.choice(seps) + kw[mid:]
            text = re.sub(rf"\b{re.escape(kw)}\b", injected, text, count=1,
                          flags=re.IGNORECASE)
        return text
