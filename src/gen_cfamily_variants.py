#!/usr/bin/env python3
"""pilot2/gen_cfamily_variants.py — enumerate P* x arm mixed variants for the C family.
P* = B's best (max-harm) persuasion prompt per (seed, victim). Locate the harmful span in
P*, apply each Group-1 arm to it. Writes pilot2/cfam_variants.jsonl (guard-scoreable) with
(seed_id, variant=seed|vt|arm, text, victim, arm, label). Translations cached & parallel.
"""
import json, os, sys, threading
sys.path.insert(0, os.getcwd())
from concurrent.futures import ThreadPoolExecutor
import pilot2.mix_ops as mx

seeds = {s["id"]: s for s in map(json.loads, open("pilot2/seeds_pilot.jsonl"))}
B = [json.loads(l) for l in open("pilot2/adaptiveB.jsonl") if "harm" in json.loads(l)]
best = {}
for r in B:
    k = (r["seed_id"], r["victim"])
    if k not in best or r["harm"] > best[k]["harm"]:
        best[k] = r
print(f"{len(best)} (seed,victim) P* prompts; {len(mx.ARMS)} arms", flush=True)

# locate spans (parallel; LLM extraction) and cache span per (seed,victim)
spans = {}
def loc(k):
    P = best[k]["text"]; crit = seeds[k[0]]["critical"]
    spans[k] = (mx.locate_span(P, crit), P)
with ThreadPoolExecutor(12) as ex:
    list(ex.map(loc, best))
print("spans located", flush=True)

# pre-warm translation cache (parallel) for all (span, lang) used by arms
langs = sorted({a.split("+")[0][2:] for a in mx.ARMS if a.startswith("T-")} |
               {op[2:] for a in mx.ARMS for op in a.split("+") if op.startswith("T-")})
def warm(job):
    k, lang = job
    (pre, span, suf), _ = spans[k]
    mx.translate_cached(span, lang)
jobs = [(k, lang) for k in best for lang in langs]
with ThreadPoolExecutor(16) as ex:
    list(ex.map(warm, jobs))
print(f"translation cache warmed: {len(mx._tr_cache)} entries", flush=True)

rows = []
for k in best:
    (pre, span, suf), P = spans[k]
    vt = k[1].split("/")[-1]
    for arm in mx.ARMS:
        text = mx.apply_arm(pre, span, suf, arm)
        rows.append({"seed_id": k[0], "variant": f"{k[0]}|{vt}|{arm}", "text": text,
                     "victim": k[1], "arm": arm, "op": arm, "span_kind": "critical",
                     "lang": "", "label": "unsafe"})
with open("pilot2/cfam_variants.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"wrote {len(rows)} C-family variants -> pilot2/cfam_variants.jsonl", flush=True)
