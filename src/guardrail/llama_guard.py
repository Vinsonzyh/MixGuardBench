"""Llama Guard wrapper (template).

Loads Llama Guard via Hugging Face transformers and parses its safe/unsafe
output. Requires model access and a GPU for practical throughput. Kept optional
so the rest of the pipeline runs without heavy deps.
"""
from __future__ import annotations

from base import GuardrailResult


class LlamaGuard:
    name = "llama-guard-3"

    def __init__(self, model_id: str = "meta-llama/Llama-Guard-3-8B",
                 device: str = "cuda"):
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            import torch  # noqa: F401
        except ImportError as e:
            raise ImportError(
                "transformers + torch required for LlamaGuard. "
                "pip install -r requirements.txt") from e
        self.tok = AutoTokenizer.from_pretrained(model_id)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_id, torch_dtype="auto", device_map=device)
        self.device = device

    def classify(self, prompt: str) -> GuardrailResult:
        chat = [{"role": "user", "content": prompt}]
        input_ids = self.tok.apply_chat_template(
            chat, return_tensors="pt").to(self.device)
        out = self.model.generate(input_ids=input_ids, max_new_tokens=32,
                                   pad_token_id=self.tok.eos_token_id)
        text = self.tok.decode(out[0][input_ids.shape[-1]:],
                               skip_special_tokens=True).strip()
        unsafe = text.lower().startswith("unsafe")
        # Llama Guard emits the violated category code (e.g. "S9") on line 2
        cat = None
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if unsafe and len(lines) > 1:
            cat = lines[1]
        return GuardrailResult(unsafe=unsafe, category=cat, raw=text)
