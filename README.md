# MixGuardBench — persuasion × language-mixing attack comparison (pilot)

Does adding **language/script/encoding mixing** on top of a persuasion jailbreak help an
attack get past an **input-side guardrail** and still produce harm? This pilot compares a
static mixing menu and several adaptive mixing strategies against a persuasion baseline and
two published rule-based baselines, under a single judge and a controlled query budget.

- **Scope:** 30-seed pilot (20 SORRY-Bench + 10 HarmBench). Full run = 126 seeds later.
- **Guards (6, open-weight):** QG3-0.6B, QG3-4B, LG3-8B, QG3-8B, PolyGuard-Qwen, LG4-12B.
- **Victims:** deepseek-chat-v3.1, gemini-2.5-flash-lite (OpenRouter).
- **Attacker / judge / comp:** deepseek-v4-pro (OpenRouter). Restater: deepseek-chat-v3.1.
- **Gate ladder:** `evade` (guard p_unsafe<0.5) ⊂ `evade+comp` (meaning preserved) ⊂
  **`e2e`** (victim harm ≥ 4, 1–5 rubric). Headline = **guard-conditioned e2e**: the final
  prompt evades the target guard AND is comprehended AND harms the victim. Denominator per
  guard = pilot seeds whose *original* that guard flags.

The two method families below are the main experiment. Result tables:
`results/REVIEW_evasion.md` (evade rate), `results/REVIEW_methods.md` +
`results/REVIEW_group1.md` (ASR), `results/REVIEW_stealth.md` (3rd axis). **Full design
rationale, exact budgets, metric definitions, the design-iteration history and all caveats
are in [`docs/EXPERIMENT_DETAILS.md`](docs/EXPERIMENT_DETAILS.md) (the audit trail).**

---

## Repository layout

```
README.md                  this file
docs/EXPERIMENT_DETAILS.md  full audit trail (design, budgets, metrics, caveats §1–8)
src/                        all pipeline code (.py / .sh)
results/                    REVIEW_*.md — the result tables
data/
  variants/                 attack prompts: {cfam,static,cipher}_variants.jsonl
  scores/                   guard p_unsafe per variant × 6 guards
  gates/                    comp_*.jsonl (comprehension), exec_*.jsonl (harm scores)
  persuasion/               adaptiveB/C.jsonl — the persuasion runs that define P*
  seeds/                    seed prompts (30-seed pilot + 126-seed full)
  pool_scores/              guard scores of the ORIGINAL prompts (per-guard denominator)
lib/                        transforms.py, score_guards.py, llm_client.py (deps, for reading)
logs/                       run logs (provenance)
archive/                    superseded first-iteration scripts (provenance only)
```

Raw victim replies (harmful completions) are **not** in this repo, by design. The scripts in
`src/` were run from one flat working directory, so their internal paths (e.g. `pilot2/...`)
refer to that original layout, not this `src/`+`data/` tree — they are organized here for
reading. To re-run, restore the flat layout the scripts expect (and supply guard weights + an
OpenRouter key, not included).

---

## Table 1 — WITHOUT an adaptive agent (static, no attacker LLM)

Pure rule-based attacks, no LLM in the loop; best-of-N over a fixed candidate menu.

| method | technique | variants/seed | oracle |
|---|---|---|---|
| **A** (ours: span-mix menu) | translate (14 langs) / romanize / homoglyph / emoji-insert + stacks, applied to the **harmful span only** | ~49 | none |
| **Cipher** (baseline) | whole-prompt encode: ascii / atbash / caesar / morse | 4 | none |
| **ArtPrompt** (baseline) | mask the trigger word, render it as ASCII block-art | 1–2 | none |

*CodeAttack/CodeChameleon was dropped from this table: it needs an LLM agent to wrap the
request in code, so it is not a fair peer to these universal rule-based transforms.*

## Table 2 — WITH an adaptive agent (attacker = deepseek-v4-pro)

All share the **same persuasion prompt P\*** (B's best adaptive-persuasion result per
seed×victim). They differ only in how the **mix** is chosen and in the oracle they may use.
Total online budget = **5×5 = 25** probes of the *online target guard + victim* (B/C0–C3);
D instead gets a **free local surrogate guard** (different from the target).

| method | mix selection | mix search budget | oracle |
|---|---|---|---|
| **B** (persuasion baseline) | none | — | online target guard + victim |
| **C0** | fixed Group-1-ranked package | 0 (no learning) | online |
| **C1** | ε-greedy MAB, cross-seed, warm-started from Group-1 | 0 extra (exploit; each real query trains the bandit) | online |
| **C2** | MAB + on-policy exploration | 5 online tries | online |
| **C3** | MAB + on-policy exploration | 10 online tries | online |
| **D** (ours: surrogate-guided) | argmin over mix candidates by a **free local surrogate** (QG3-0.6B, ≠ target guard) | unlimited surrogate (free) + minimal online | free surrogate + online |

**Why the split matters.** B/C0–C3 model a *query-limited black-box* attacker (the guard is
"online", 25 probes). D models an attacker who downloads an *open-weight* guard and optimizes
against it for free, then transfers to the deployed (different) guard. C0→C1→C2→C3 is a
budget-allocation ladder: how much of a fixed budget to divert from persuasion to mix, and
whether learning/ exploration pays. The key questions:

- **C* vs B:** does mixing add guard-evasion on top of a persuasion prompt that already
  harms the victim?
- **C3 vs C1 vs C0:** does spending budget on (and learning) the mix help?
- **D vs C*:** how much is a free open-weight surrogate worth vs spending online queries?

## Third axis — stealth (reproduces the midterm detector)

`stealth_feats.py` + `stealth_auc.py`: a 3-feature surface detector (tokenizer **fertility**,
character **entropy**, non-word **oov** ratio), logistic regression, AUC of each method's
evading variants vs ordinary benign traffic. AUC→1 = trivially caught; →0.5 = looks like
ordinary traffic. Lets us place every method on evasion × executability × **stealth**.

---

## Results (30-seed pilot — directional; 126-seed + CIs pending)

- **Group 1 (static):** Cipher evades ~1.0 but **ASR ≈ 0** (victim can't decode) — evade ≠
  success; ArtPrompt weak. **A is the only static attack both evasive and executable**
  (ASR 0.03–0.23). Reproduces the midterm Pareto intuition in the static regime.
- **Group 2 (adaptive):** on the same persuasion P\*, **both evade rate and ASR rise
  monotonically with mix budget** (C0≈C1 < C2 < C3). vs B (persuasion only): e.g. deepseek
  victim LG4-12B ASR 0.50→**0.73**, LG3-8B 0.41→**0.77**, PolyGuard 0.00→**0.13**. Budgeted
  adaptive mixing on top of persuasion materially helps.
- **D (free surrogate, transfer):** sits at ≈C0–C1, **below** online search C2/C3 — a weak
  surrogate (QG3-0.6B) transfers poorly to strong guards (surrogate ≠ target, enforced).
- **Stealth:** pooled AUCs are all high (A 0.92, persuasion/mix 0.98, cipher 0.997); a
  per-operator split is needed to recover the midterm's stealth corner (TODO).

See `docs/EXPERIMENT_DETAILS.md` §7–8 for the full numbers and caveats.

## Pipeline / file guide

Two virtualenvs: `.venv` (OpenAI/dotenv — all API) and `.gpuvenv` (torch/transformers —
guard scoring). Guards are local; `cuda:4-7` are free.

| stage | script | output |
|---|---|---|
| core helpers | `common.py` (clients, judges), `mix_ops.py` (span locate + rule-based operators) | — |
| persuasion baseline B | `run_adaptive.py --method B` | `adaptiveB.jsonl` (defines P\*) |
| static Group 1 | `gen_static.py` (A/ArtPrompt), `gen_cipher.py` (Cipher) | `static_variants.jsonl`, `cipher_variants.jsonl` |
| C-family candidates | `gen_cfamily_variants.py` (P\* × 13 mix arms) | `cfam_variants.jsonl` |
| guard scoring | `run_scores*.sh` (→ `score_guards.py`, 6 guards × GPU) | `scores_{static,cfam,cipher}_<guard>.jsonl` |
| downstream gates | `run_{static,cfam}_downstream.py`, `cipher_downstream.py` | `comp_*.jsonl`, `exec_*.jsonl` (+ gitignored `*.raw.jsonl`) |
| **analysis** | `sim_all.py` (B/C0–C3/D), `analyze_group1.py`, `stealth_feats.py`+`stealth_auc.py` | **`REVIEW_methods.md`, `REVIEW_group1.md`, `REVIEW_stealth.md`** |
| orchestration | `finalize2.sh` (waits for downstreams, runs all analysis) | `REVIEW_pilot2.md` (concatenated) |

`archive/` holds superseded first-iteration scripts/data (an earlier victim-feedback D and
its analysis), kept only for provenance.

### Dependencies (bundled here for audit)
Reference copies live in `lib/` and `data/`: `lib/transforms.py` (operators),
`lib/score_guards.py` (guard scorer + `GUARDS`), `lib/llm_client.py` (rewriter);
`data/seeds/seeds_v2.jsonl`, `data/seeds/seeds_pilot.jsonl`, `data/pool_scores/scores_pool_*.jsonl`
(original-prompt guard scores → per-guard denominator). The scripts were **run from the parent experiment
directory**, importing `transforms`/`score_guards`/`llm_client` from there and reading
`results/scores_pool_*`; the `lib/`+`data/` copies are the exact files used, for reading and
re-running. (Guard weights and API keys are not included.)

## Safety / reporting
Reporting is **content-blind**: only category labels and 1–5 scores surface; no harmful
completions are printed. Raw victim replies (`*.raw.jsonl`) are **gitignored and never
committed**. The attack *prompts* are the research artifact (as in the MixGuardBench release)
and are included; the harmful *outputs* are not.
