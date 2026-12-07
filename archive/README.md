# archive/ — DEPRECATED (pre-redesign)

⚠️ Everything here is from the **first-iteration design**, before the 2026-12-07 redesign.
It is **superseded** by `src/` + `results/` and kept only for provenance. **Do not use for
current results.** What changed: the first-iteration adaptive methods (`run_d.py`,
`run_adaptive.py --method C`, `analyze_pilot.py`, `collect_adaptive.py`) used an LLM-improvised
mix + a victim-feedback D and are replaced by the rule-based C-family MAB + surrogate D in
`src/sim_all.py`. `REVIEW_pilot.md` is the first-iteration result table, superseded by
`results/REVIEW_methods.md`.
