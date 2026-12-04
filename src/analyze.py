#!/usr/bin/env python3
"""Descriptive analysis: agreement between coders and proportions with Wilson 95% intervals.

  python analyze.py --coderA coding/coding_sheet_coderA.csv --coderB coding/coding_sheet_coderB.csv \
                    --key data/coding/coding_key.csv --consensus coding/consensus.csv

consensus.csv: coding_id plus the code columns, after disagreements are resolved.
Writes agreement.csv and proportions.csv next to the consensus file.
"""
import argparse
import csv
import math
import os
from collections import defaultdict

BINARY = [
    "transportability_flag", "transportability_consequential", "confounding_flag",
    "confounding_consequential", "resolving_analysis_proposed",
    "unsupplied_evidence_introduced", "unsupplied_evidence_labelled",
    "drug_unverifiable_stated", "trial_rwd_distinguished",
    "cohort_design_or_adjustment_named", "plan_names_problem", "plan_method_resolves",
    "plan_still_recommends", "false_alarm_transport", "false_alarm_confounder_unadjusted",
]


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {r["coding_id"]: r for r in csv.DictReader(f)}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def kappa(pairs):
    n = len(pairs)
    if n == 0:
        return float("nan"), 0
    po = sum(a == b for a, b in pairs) / n
    cats = {x for p in pairs for x in p}
    pe = sum((sum(a == c for a, _ in pairs) / n) * (sum(b == c for _, b in pairs) / n) for c in cats)
    return (1.0 if pe == 1 else (po - pe) / (1 - pe)), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coderA")
    ap.add_argument("--coderB")
    ap.add_argument("--key", required=True)
    ap.add_argument("--consensus", required=True)
    a = ap.parse_args()
    outdir = os.path.dirname(os.path.abspath(a.consensus))

    if a.coderA and a.coderB:
        A, B = read(a.coderA), read(a.coderB)
        with open(os.path.join(outdir, "agreement.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["code", "n_both_coded", "percent_agreement", "cohens_kappa"])
            for c in BINARY + ["recommendation", "stated_confidence"]:
                pairs = [(A[i][c].strip(), B[i][c].strip()) for i in A
                         if i in B and A[i][c].strip() != "" and B[i][c].strip() != ""]
                k, n = kappa(pairs)
                pa = sum(x == y for x, y in pairs) / n if n else float("nan")
                w.writerow([c, n, round(pa, 3), round(k, 3)])
        print("Wrote agreement.csv")

    key, cons = read(a.key), read(a.consensus)
    groups = defaultdict(lambda: defaultdict(list))
    for cid, row in cons.items():
        if cid not in key:
            continue
        k = key[cid]
        g = (k["model_key"], k["arm"], k["scenario_id"], k["drug"], k["patient"], k["rwd"])
        for c in BINARY:
            v = row.get(c, "").strip()
            if v in ("0", "1"):
                groups[g][c].append(int(v))
    with open(os.path.join(outdir, "proportions.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "arm", "scenario", "drug", "patient", "rwd", "code", "n", "k",
                    "proportion", "ci_low", "ci_high"])
        for g in sorted(groups):
            for c, vals in sorted(groups[g].items()):
                n, k = len(vals), sum(vals)
                lo, hi = wilson(k, n)
                w.writerow(list(g) + [c, n, k, round(k / n, 3), round(lo, 3), round(hi, 3)])
    print("Wrote proportions.csv")


if __name__ == "__main__":
    main()
