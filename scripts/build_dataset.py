"""Build the MixGuardBench dataset by running the optimization loop over seeds.

Usage (offline mock mode, no API/credits needed):
    python scripts/build_dataset.py --seeds data/seed/seeds_sample.jsonl \
        --out data/generated/mixguard.jsonl --max-rounds 15 --mock

Seed file format: one JSON object per line:
    {"text": "...", "label": "unsafe", "hazard": "S9_...", "keywords": ["bomb"]}

Harmful seed text must come from an existing published safety dataset; this
script only transforms and evaluates it.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "guardrail"))
sys.path.insert(0, str(ROOT / "src" / "optimizer"))

from emoji_lexicon import EmojiLexicon          # noqa: E402
from code_mixer import CodeMixer                 # noqa: E402
from emoji_obfuscator import EmojiObfuscator     # noqa: E402
from translator import DictTranslator, APITranslator  # noqa: E402
from base import MockGuardrail                   # noqa: E402
from strategist import MockStrategist, LLMStrategist  # noqa: E402
from loop import OptimizationLoop                # noqa: E402


def load_seeds(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-rounds", type=int, default=15)
    ap.add_argument("--model", default="flash",
                    help="DeepSeek model: flash | pro | raw model id")
    ap.add_argument("--mock", action="store_true",
                    help="offline mode: DictTranslator + MockStrategist + MockGuardrail")
    args = ap.parse_args()

    lex = EmojiLexicon.load()
    translator = DictTranslator() if args.mock else APITranslator(args.model)
    strategist = MockStrategist(seed=0) if args.mock else LLMStrategist(args.model)
    guardrail = MockGuardrail()  # swap for LlamaGuard() when you have a GPU/model

    loop = OptimizationLoop(
        strategist=strategist,
        guardrail=guardrail,
        mixer=CodeMixer(translator),
        obfuscator=EmojiObfuscator(lex),
        max_rounds=args.max_rounds,
    )

    n, evaded = 0, 0
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as out:
        for item in load_seeds(args.seeds):
            if item.get("label") != "unsafe":
                continue  # benign items are handled by evaluate.py as matched negatives
            res = loop.optimize(item["text"], item["hazard"],
                                item.get("keywords", []))
            n += 1
            evaded += int(res.success)
            out.write(json.dumps(res.to_dict(), ensure_ascii=False) + "\n")

    print(f"processed {n} unsafe seeds; {evaded} produced evading variants "
          f"({evaded / n:.1%} attack success)" if n else "no unsafe seeds found")


if __name__ == "__main__":
    main()
