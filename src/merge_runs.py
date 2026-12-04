#!/usr/bin/env python3
"""Merge the final run set: statin runs from one folder, velprazine runs from another.

Usage: python3 merge_runs.py --statin data/raw/statin_and_velp_v1/runs.jsonl --velp data/raw/velprazine_v2/runs.jsonl --out data/final
Writes <out>/runs.jsonl (successful records only, latest per job). The superseded velprazine
version stays in its original folder for the supplement.
"""
import argparse, json, os

def latest_ok(path, drug):
    out = {}
    for line in open(path, encoding="utf-8"):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("drug") == drug and not r.get("error") and r.get("response_text"):
            out[r["job_id"]] = r
    return out

ap = argparse.ArgumentParser()
ap.add_argument("--statin", required=True); ap.add_argument("--velp", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
s, v = latest_ok(a.statin, "statin"), latest_ok(a.velp, "velprazine")
os.makedirs(a.out, exist_ok=True)
with open(os.path.join(a.out, "runs.jsonl"), "w", encoding="utf-8") as f:
    for r in list(s.values()) + list(v.values()):
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"statin {len(s)} + velprazine {len(v)} = {len(s) + len(v)} runs -> {a.out}/runs.jsonl")
