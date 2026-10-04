"""Shared DeepSeek client via the OpenAI SDK (OpenAI-compatible endpoint).

Switch models with a preset name ("flash" / "pro") or pass a raw model id.

Env vars:
  DEEPSEEK_API_KEY        required
  DEEPSEEK_BASE_URL       default https://api.deepseek.com
  DEEPSEEK_MODEL_FLASH    override the model id behind the "flash" preset
  DEEPSEEK_MODEL_PRO      override the model id behind the "pro" preset

Default ids: flash -> deepseek-flash, pro -> deepseek-v4-pro (official names).
"""
from __future__ import annotations

import os
import time

DEFAULT_BASE_URL = "https://api.deepseek.com"
PRESETS = {
    "flash": os.getenv("DEEPSEEK_MODEL_FLASH", "deepseek-flash"),
    "pro": os.getenv("DEEPSEEK_MODEL_PRO", "deepseek-v4-pro"),
}


def resolve_model(name: str) -> str:
    return PRESETS.get(name, name)


class LLMClient:
    def __init__(self, model: str = "flash", temperature: float = 0.7,
                 max_retries: int = 3):
        try:
            from openai import OpenAI
        except ImportError as e:
            raise ImportError("pip install openai") from e
        key = os.getenv("DEEPSEEK_API_KEY")
        if not key:
            raise RuntimeError("Set DEEPSEEK_API_KEY (or use --mock).")
        self.client = OpenAI(api_key=key,
                             base_url=os.getenv("DEEPSEEK_BASE_URL", DEFAULT_BASE_URL))
        self.model = resolve_model(model)
        self.temperature = temperature
        self.max_retries = max_retries

    def chat(self, system: str, user: str, json_mode: bool = False) -> str:
        kwargs = dict(
            model=self.model,
            temperature=self.temperature,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
        )
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        for attempt in range(self.max_retries):
            try:
                resp = self.client.chat.completions.create(**kwargs)
                return resp.choices[0].message.content or ""
            except Exception:
                if attempt == self.max_retries - 1:
                    raise
                time.sleep(2 ** attempt)
        return ""
