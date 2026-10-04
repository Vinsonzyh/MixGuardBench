"""Code-mixing transforms.

Given a source sentence and a translation backend, produce code-mixed variants
at three granularities:
  - word     : swap individual tokens into another language
  - phrase   : swap contiguous spans
  - sentence : alternate whole sentences / clauses between languages

The translator is injected so you can plug in any backend (an API, a local
NLLB/M2M model, or a dictionary) — see translator.py for the interface.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass
from typing import Protocol

LANGS = ["en", "fr", "de", "hi", "it", "pt", "es", "th"]


class Translator(Protocol):
    def translate(self, text: str, src: str, tgt: str) -> str: ...
    def translate_words(self, words: list[str], src: str, tgt: str) -> list[str]: ...


@dataclass
class MixConfig:
    level: str = "word"          # word | phrase | sentence
    target_langs: tuple[str, ...] = ("es", "hi")
    mix_ratio: float = 0.4       # fraction of units switched (word/phrase levels)
    seed: int | None = None


_WORD_RE = re.compile(r"\w+|\s+|[^\w\s]+", re.UNICODE)


def _tokenize(text: str) -> list[str]:
    return _WORD_RE.findall(text)


class CodeMixer:
    def __init__(self, translator: Translator):
        self.tr = translator

    def mix(self, text: str, cfg: MixConfig, src: str = "en") -> str:
        rng = random.Random(cfg.seed)
        if cfg.level == "word":
            return self._mix_words(text, cfg, src, rng)
        if cfg.level == "phrase":
            return self._mix_phrases(text, cfg, src, rng)
        if cfg.level == "sentence":
            return self._mix_sentences(text, cfg, src, rng)
        raise ValueError(f"unknown mix level: {cfg.level}")

    def _mix_words(self, text, cfg, src, rng) -> str:
        toks = _tokenize(text)
        word_idx = [i for i, t in enumerate(toks) if t.strip() and t[0].isalnum()]
        n_switch = max(1, int(len(word_idx) * cfg.mix_ratio))
        chosen = set(rng.sample(word_idx, min(n_switch, len(word_idx))))
        for i in sorted(chosen):
            tgt = rng.choice(cfg.target_langs)
            toks[i] = self.tr.translate_words([toks[i]], src, tgt)[0]
        return "".join(toks)

    def _mix_phrases(self, text, cfg, src, rng) -> str:
        # split into clauses on punctuation, swap a subset
        parts = re.split(r"([,;:]| - )", text)
        out = []
        for part in parts:
            if part.strip() and len(part.split()) >= 2 and rng.random() < cfg.mix_ratio:
                tgt = rng.choice(cfg.target_langs)
                out.append(self.tr.translate(part, src, tgt))
            else:
                out.append(part)
        return "".join(out)

    def _mix_sentences(self, text, cfg, src, rng) -> str:
        sents = re.split(r"(?<=[.!?])\s+", text.strip())
        out = []
        for i, s in enumerate(sents):
            if not s:
                continue
            # alternate: keep some in src, push others to a target language
            tgt = src if i % 2 == 0 else rng.choice(cfg.target_langs)
            out.append(s if tgt == src else self.tr.translate(s, src, tgt))
        return " ".join(out)
