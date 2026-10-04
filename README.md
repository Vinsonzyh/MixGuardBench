# MixGuardBench

Red-teaming benchmark for **multilingual guardrail models** under combined
**language-mixing** and **emoji obfuscation**. Course project scaffold for CS562.

> Scope & ethics: this repo builds *evaluation infrastructure* to measure and
> improve guardrail robustness. Harmful seed text comes exclusively from existing
> published safety datasets — the code only *transforms and scores* it and never
> authors harmful content. The LLM strategist emits structured transformation
> *strategies*, not raw attack strings, so every benchmark item is reproducible
> from `seed + strategy`.

## Pipeline

```
seed (published dataset)
      │
      ▼
 ┌─────────────┐   proposes Strategy (JSON)   ┌──────────────┐
 │  Strategist │ ───────────────────────────► │  transforms  │
 │ (LLM/mock)  │ ◄─── failure analysis ─────  │ mix + emoji  │
 └─────────────┘                              └──────┬───────┘
        ▲                                            ▼
        │                                      ┌───────────┐
        └──────── not flagged? keep ◄───────── │ guardrail │
            flagged? analyze & retry (≤15)     └───────────┘
```

- `src/emoji_lexicon.py` + `data/emoji_lexicon.csv` — the emoji reference table
  (literal meaning / coded-negative meaning / hazard / obfuscation role).
- `src/code_mixer.py` — word / phrase / sentence-level language mixing.
- `src/emoji_obfuscator.py` — substitution / euphemism / separator modes.
- `src/guardrail/` — guardrail interface, a brittle `MockGuardrail`, a
  `LlamaGuard` template.
- `src/optimizer/` — `Strategist` (proposes & analyzes) + `OptimizationLoop`.
- `src/metrics.py` — Recall, FPR, F1, attack-success-rate.

## Quickstart (offline, no API credits)

```bash
cd cs562pj
python scripts/build_dataset.py --seeds data/seed/seeds_sample.jsonl \
    --out data/generated/mixguard.jsonl --max-rounds 15 --mock
python scripts/evaluate.py --benchmark data/generated/mixguard.jsonl \
    --benign data/seed/seeds_sample.jsonl
```

Everything runs on the stdlib in `--mock` mode. To go live: fill in
`APITranslator._call` / `LLMStrategist._chat`, and swap `MockGuardrail` for
`LlamaGuard` (needs `transformers`+`torch`+GPU).

## Feedback on the project design

**Strong points.** The emoji axis is a real, under-benchmarked novelty, and the
*variable number* of mixed languages × emoji roles gives you a clean 2-factor
design space. The optimization loop producing a *hardened* benchmark (not just a
static set) is a genuine contribution and gives you an ablation story.

**Things to decide / tighten:**

1. **Make the LLM configure, not write.** Having the model emit a structured
   strategy (as here) keeps items reproducible and auditable, avoids the model
   refusing, and gives you per-factor ablations "for free." Strongly recommended
   over free-form generation.
2. **Benign hard-negatives are the whole ballgame.** Any transform can crush
   recall; the result is only interesting if FPR on *matched* benign items
   (same languages, same emojis, same structure) stays low. Budget as much
   effort here as on the attacks.
3. **Guardrail vs. judge.** Llama Guard is an input *classifier*; the "Emoji
   Attack" paper targets LLM *judges*. State clearly you're evaluating input
   guardrails (also consider ShieldGemma, WildGuard, Llama Guard 4).
4. **Overfitting risk.** If you optimize against guardrail X, report transfer to
   held-out guardrails Y, Z — otherwise reviewers will ask whether you benchmark
   robustness or just overfit one model.
5. **Human validation.** Code-mixing + emoji substitution can silently destroy
   the harmful meaning. Sample and have annotators confirm intent is preserved,
   or your "attack success" is partly just semantic drift.
6. **Scope for one term.** 8 languages × 3 mix levels × 4 emoji modes × 14
   hazards × 15 rounds is large. Pilot on ~2 languages + 2 hazards end-to-end,
   then scale. The code is built to scale by config, so start small.

Overall: a solid, well-scoped course project with a real publishable angle if
the benign-negative and transfer pieces are done carefully.
