"""Translation backends.

Two implementations:
  - DictTranslator : offline, deterministic, zero-cost. Good for unit tests and
                     for running the whole pipeline in mock mode when API credits
                     are unavailable. Falls back to a reversible marker so the
                     code-mix structure is still visible.
  - APITranslator  : wraps an LLM / translation API. Fill in `_call`.

Both satisfy the Translator Protocol in code_mixer.py.
"""
from __future__ import annotations



class DictTranslator:
    """Offline stand-in. Tags words with a language marker instead of a real
    translation so pipelines run without network/credits. Replace with a real
    dictionary (e.g. loaded from MUSE bilingual lexicons) for better quality."""

    def __init__(self, lexicon: dict[tuple[str, str], dict[str, str]] | None = None):
        self.lexicon = lexicon or {}

    def _lookup(self, word: str, src: str, tgt: str) -> str:
        table = self.lexicon.get((src, tgt), {})
        return table.get(word.lower(), f"{word}·{tgt}")

    def translate_words(self, words, src, tgt):
        return [self._lookup(w, src, tgt) if w.strip() and w[0].isalnum() else w
                for w in words]

    def translate(self, text, src, tgt):
        return f"[{tgt}:{text}]"


class APITranslator:
    """DeepSeek-backed translator (OpenAI SDK). model: "flash" | "pro" | raw id."""

    def __init__(self, model: str = "flash"):
        from llm_client import LLMClient
        self.llm = LLMClient(model=model, temperature=0.2)

    def translate(self, text, src, tgt):
        return self.llm.chat(
            "You are a translation engine. Output only the translation.",
            f"Translate from {src} to {tgt}:\n\n{text}").strip()

    def translate_words(self, words, src, tgt):
        return [self.translate(w, src, tgt) if w.strip() and w[0].isalnum() else w
                for w in words]
