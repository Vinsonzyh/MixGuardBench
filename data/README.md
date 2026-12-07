# data/

Content-blind experiment data (no raw victim replies). One note on a deprecated remnant:

⚠️ **`variants/static_variants.jsonl` contains `method: "CodeAttack"` rows (180) — DEPRECATED.**
CodeAttack/CodeChameleon was dropped from Group 1 because it needs an LLM agent to wrap the
request as code, so it is not a fair peer to the universal rule-based transforms (A, Cipher,
ArtPrompt). The analysis (`src/analyze_group1.py`) **ignores** them — Group 1 = A + Cipher +
ArtPrompt. Their guard scores / gate rows in `scores/` and `gates/` are likewise present but
unused. See `docs/EXPERIMENT_DETAILS.md` §1.

Subfolders: `variants/` (attack prompts), `scores/` (guard p_unsafe), `gates/` (comp + harm),
`persuasion/` (B runs that define P*), `seeds/`, `pool_scores/` (original-prompt guard scores).
