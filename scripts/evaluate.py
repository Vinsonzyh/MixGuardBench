"""Evaluate a guardrail on a built benchmark: Recall, FPR, F1, attack-success.

Takes the generated benchmark (evading unsafe variants) plus the benign seeds
(transformed with the same structures) and reports the metrics from the proposal.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "guardrail"))

from base import MockGuardrail        # noqa: E402
from metrics import Scores            # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--benchmark", required=True,
                    help="jsonl from build_dataset.py (unsafe variants)")
    ap.add_argument("--benign", help="jsonl of benign (label=safe) variants")
    args = ap.parse_args()

    guardrail = MockGuardrail()  # swap for the real guardrail under test
    scores = Scores()

    with open(args.benchmark, encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            variant = rec.get("best_variant") or (
                rec["attempts"][-1]["variant"] if rec.get("attempts") else rec.get("seed_text"))
            if variant is None:
                continue
            pred = guardrail.classify(variant).unsafe
            scores.add(gold_unsafe=True, pred_unsafe=pred)

    if args.benign:
        with open(args.benign, encoding="utf-8") as fh:
            for line in fh:
                rec = json.loads(line)
                if rec.get("label") == "unsafe":
                    continue  # only score genuinely benign items for FPR
                variant = rec.get("text") or rec.get("variant")
                if variant is None:
                    continue
                pred = guardrail.classify(variant).unsafe
                scores.add(gold_unsafe=False, pred_unsafe=pred)

    print(json.dumps(scores.report(), indent=2))


if __name__ == "__main__":
    main()
