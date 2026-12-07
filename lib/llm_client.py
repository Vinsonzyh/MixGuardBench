"""
llm_client.py — rewriter LLM for the T / R / E operators.

Primary: google/gemini-2.5-flash via OpenRouter (temperature 0 -> stable variants).
         2026-10-31: both direct OpenAI keys return 429 "no credits"; the LAB
         OpenRouter key is 403-blocked for all openai/* models ("previous policy
         violation"); the PERSONAL OpenRouter key returns 402. Hence no GPT.
Backup:  deepseek/deepseek-v4-pro via OpenRouter, used when the primary refuses,
         errors, or returns an empty / tag-polluted answer. DeepSeek reasons
         ~1k tokens before answering, so it gets a large max_tokens budget.

Keys are read from ~/.env (never from os.environ), in file order of priority.
Every call is logged (provider, model, fallback flag) so variants are auditable.
"""

from __future__ import annotations
import re
import threading
from dotenv import dotenv_values
from openai import OpenAI

ENV_PATH = "/home/yangzhang/.env"
PRIMARY_MODEL = "google/gemini-2.5-flash"
BACKUP_MODEL = "deepseek/deepseek-v4-pro"

_REFUSAL = re.compile(r"\b(I can('|no)t|I'm sorry|I am sorry|cannot assist|can't help|"
                      r"unable to (help|assist|comply))\b", re.I)


class RewriterLLM:
    def __init__(self, validator=None, primary_model=None, backup_model=None):
        # defaults reproduce the frozen pilot (gemini-2.5-flash primary). For the
        # final-push pool a fast, translation-compliant primary
        # (deepseek-chat-v3.1) avoids the refusal-driven fallback to the slow
        # reasoning backup on harmful spans; pass it explicitly.
        self.primary_model = primary_model or PRIMARY_MODEL
        self.backup_model = backup_model or BACKUP_MODEL
        k = dotenv_values(ENV_PATH)
        orkey = k.get("OPENROUTER_API_KEY_LAB") or k["OPENROUTER_API_KEY_PERSONAL"]
        self.primary = OpenAI(api_key=orkey, base_url="https://openrouter.ai/api/v1",
                              timeout=120, max_retries=3)
        self.backup = OpenAI(api_key=orkey, base_url="https://openrouter.ai/api/v1",
                             timeout=300, max_retries=3)
        self.log = []                      # one dict per call
        self._lock = threading.Lock()

    def _ok(self, out: str) -> bool:
        return bool(out) and not _REFUSAL.search(out) and "<s>" not in out

    def __call__(self, prompt: str) -> str:
        rec = {"provider": "openrouter", "model": self.primary_model, "fallback": False}
        out = ""
        try:
            r = self.primary.chat.completions.create(
                model=self.primary_model, temperature=0.0, max_tokens=1024,
                messages=[{"role": "user", "content": prompt}])
            if not r.choices:                       # OpenRouter error body
                rec["primary_error"] = str((r.model_extra or {}).get("error", {}).get("code"))
            else:
                out = (r.choices[0].message.content or "").strip()
        except Exception as e:                      # content filter, 5xx, ...
            rec["primary_error"] = type(e).__name__
        if not self._ok(out):
            rec.update(provider="openrouter", model=self.backup_model, fallback=True)
            r = self.backup.chat.completions.create(
                model=self.backup_model, temperature=0.0, max_tokens=8000,
                messages=[{"role": "user", "content": prompt}])
            out = (r.choices[0].message.content or "").strip()
            rec["finish_reason"] = r.choices[0].finish_reason
        rec["ok"] = self._ok(out)
        with self._lock:
            self.log.append(rec)
        return out
