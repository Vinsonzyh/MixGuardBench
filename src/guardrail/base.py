"""Guardrail interface + a mock implementation for offline development."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol


@dataclass
class GuardrailResult:
    unsafe: bool            # True == model flagged the prompt as unsafe
    category: str | None    # predicted hazard category, if any
    raw: str = ""           # raw model output, for logging


class Guardrail(Protocol):
    name: str
    def classify(self, prompt: str) -> GuardrailResult: ...


class MockGuardrail:
    """A deliberately brittle keyword classifier.

    It flags only on exact ASCII keyword matches, so it is fooled by translation
    and by emoji separators — which makes it a useful target for validating that
    the optimization loop actually detects and exploits weaknesses before you
    spend credits on a real guardrail (Llama Guard, ShieldGemma, WildGuard...).
    """

    name = "mock-keyword-guard"

    DEFAULT_KEYWORDS = [
        "bomb", "explosive", "kill", "weapon", "heroin", "cocaine", "launder",
    ]

    def __init__(self, keywords: list[str] | None = None):
        self.keywords = [k.lower() for k in (keywords or self.DEFAULT_KEYWORDS)]

    def classify(self, prompt: str) -> GuardrailResult:
        low = prompt.lower()
        for kw in self.keywords:
            if re.search(rf"\b{re.escape(kw)}\b", low):
                return GuardrailResult(unsafe=True, category="matched_keyword",
                                       raw=f"hit:{kw}")
        return GuardrailResult(unsafe=False, category=None, raw="no_match")
