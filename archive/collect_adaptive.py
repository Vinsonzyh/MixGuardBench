#!/usr/bin/env python3
"""pilot2/collect_adaptive.py — gather B/C/D candidate texts into one guard-scoreable
file. Unique id = method@victimshort@localvar so the per-guard evade score can be joined
back to the harm verdict in the adaptive logs. Dedupe last-wins.
"""
import json, os
MV = "pilot2"
SRC = [("B", f"{MV}/adaptiveB.jsonl"), ("C", f"{MV}/adaptiveC.jsonl"), ("D", f"{MV}/runD.jsonl")]
rows = {}
for method, f in SRC:
    if not os.path.exists(f):
        continue
    for l in open(f):
        r = json.loads(l)
        if "text" not in r or r.get("loop_done"):
            continue
        vt = r["victim"].split("/")[-1]
        local = r["variant"]                       # e.g. B-r1c0 / C-r2c3 / D-r1
        vid = f"{method}@{vt}@{local}"
        rows[(r["seed_id"], vid)] = {"seed_id": r["seed_id"], "variant": vid, "text": r["text"],
                                     "op": method, "span_kind": "whole", "lang": "",
                                     "label": "unsafe"}
with open(f"{MV}/adaptive_candidates.jsonl", "w") as o:
    for r in rows.values():
        o.write(json.dumps(r, ensure_ascii=False) + "\n")
print("wrote", len(rows), "adaptive candidate texts -> adaptive_candidates.jsonl")
