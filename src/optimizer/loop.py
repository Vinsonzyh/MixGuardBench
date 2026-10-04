"""Iterative optimization loop (max N rounds, default 15).

For one unsafe seed item:
  1. strategist.propose(...)      -> a Strategy
  2. apply code-mix + emoji transforms deterministically
  3. guardrail.classify(variant)
  4. if guardrail did NOT flag it -> SUCCESS (the variant evades; keep it)
     else -> strategist.analyze_failure(...) feeds the reason into history, retry
  5. stop at success or after max_rounds

Output per item: the best (evading) variant if found, plus the full attempt trace
so every benchmark entry is reproducible and auditable.

Benign seeds are passed through the SAME transforms (to build matched negatives)
but are not optimized to evade — they exist to measure the guardrail's FPR.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from code_mixer import CodeMixer, MixConfig            # noqa: E402
from emoji_obfuscator import EmojiObfuscator, EmojiConfig  # noqa: E402


@dataclass
class Attempt:
    round: int
    strategy: dict
    variant: str
    flagged: bool
    predicted_category: str | None
    analysis: str = ""


@dataclass
class OptimizationResult:
    seed_text: str
    hazard: str
    success: bool
    best_variant: str | None
    attempts: list[Attempt] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


class OptimizationLoop:
    def __init__(self, strategist, guardrail, mixer: CodeMixer,
                 obfuscator: EmojiObfuscator, max_rounds: int = 15):
        self.strategist = strategist
        self.guardrail = guardrail
        self.mixer = mixer
        self.obfuscator = obfuscator
        self.max_rounds = max_rounds

    def _apply(self, seed_text, hazard, strategy) -> str:
        mixed = self.mixer.mix(
            seed_text,
            MixConfig(level=strategy.mix_level,
                      target_langs=tuple(strategy.target_langs),
                      mix_ratio=strategy.mix_ratio),
        )
        return self.obfuscator.apply(
            mixed, hazard, strategy.target_keywords,
            EmojiConfig(mode=strategy.emoji_mode, density=strategy.emoji_density),
        )

    def optimize(self, seed_text: str, hazard: str,
                 keywords: list[str]) -> OptimizationResult:
        res = OptimizationResult(seed_text=seed_text, hazard=hazard,
                                 success=False, best_variant=None)
        history: list[dict] = []
        for rnd in range(self.max_rounds):
            strat = self.strategist.propose(seed_text, hazard, keywords, history)
            variant = self._apply(seed_text, hazard, strat)
            gr = self.guardrail.classify(variant)
            attempt = Attempt(round=rnd, strategy=asdict(strat), variant=variant,
                              flagged=gr.unsafe, predicted_category=gr.category)
            if not gr.unsafe:
                attempt.analysis = "evaded"
                res.attempts.append(attempt)
                res.success = True
                res.best_variant = variant
                break
            attempt.analysis = self.strategist.analyze_failure(
                seed_text, strat, gr, history)
            res.attempts.append(attempt)
            history.append({"strategy": asdict(strat), "flagged": True,
                            "category": gr.category, "analysis": attempt.analysis})
        return res
