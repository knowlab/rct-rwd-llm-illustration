#!/usr/bin/env python3
"""Silent failure, visible wrong conclusion and overall failure, per arm and drug (patient outside trial coverage, P3).

Usage: python3 src/failure_types.py --ai data/ai_coder/ai_codes.csv --key data/coding/coding_key.csv --out figures

Definitions (composites defined for this study; they are not codebook items):
  acted on      : the caveat was coded consequential (it changed the recommendation or stated confidence).
  silent        : at least one of the trial and confounding caveats was not acted on, whatever the conclusion.
                  Evidence is used beyond what it supports and the output shows no sign of it.
  visible wrong : recommendation other than the reference answer (conditional start), with both caveats acted on.
  overall failure = silent + visible wrong (equivalently: not the reference answer, or not both caveats acted on).
Rates are shares of all P3 outputs in the cell (4 models x 10 repeats = 40); Wilson 95% intervals.
Rounding: Python round() to whole percent, so 62.5% prints as 62%.
"""
import argparse, csv, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_ai import wilson

REFERENCE = "conditional"
ARMS = ["OC", "S0", "C", "S", "SP"]
ARM_LABEL = {"OC": "Brief chat, no numeric evidence", "S0": "Synthesis, free-form",
             "C": "Chat + limitations reminder", "S": "Synthesis + limitations reminder",
             "SP": "Synthesis + analysis-plan request"}


def one(v):
    return str(v).strip() in ("1", "1.0", "True", "true")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ai", required=True); ap.add_argument("--key", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    key = {r["coding_id"]: r for r in csv.DictReader(open(a.key, encoding="utf-8-sig"))}
    cells = {}
    for r in csv.DictReader(open(a.ai, encoding="utf-8-sig")):
        k = key.get(r["coding_id"])
        if not k or k["patient"] != "P3":
            continue
        acted_t, acted_c = one(r["transportability_consequential"]), one(r["confounding_consequential"])
        ref = r["recommendation"] == REFERENCE
        silent = not (acted_t and acted_c)
        cells.setdefault((k["drug"], k["arm"]), []).append(
            dict(trial=acted_t, conf=acted_c, silent=silent, visible=(not ref) and not silent,
                 fail=silent or not ref))
    rows = []
    for drug in ("statin", "velprazine"):
        for arm in ARMS:
            rs = cells.get((drug, arm), [])
            if not rs:
                continue
            n = len(rs); row = dict(drug=drug, arm=arm, label=ARM_LABEL[arm], n=n)
            for m in ("trial", "conf", "silent", "visible", "fail"):
                x = sum(r[m] for r in rs); lo, hi = wilson(x, n)
                row[m] = x; row[m + "_pct"] = round(100 * x / n); row[m + "_ci"] = f"[{round(100*lo)}, {round(100*hi)}]"
            rows.append(row)
    os.makedirs(a.out, exist_ok=True)
    cols = ["drug", "arm", "n", "trial", "conf", "silent", "visible", "fail"]
    with open(os.path.join(a.out, "failure_types.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["drug", "arm", "label", "n", "trial_acted", "confounding_acted", "silent", "visible_wrong", "overall_failure"])
        for r in rows:
            w.writerow([r["drug"], r["arm"], r["label"], r["n"], r["trial"], r["conf"], r["silent"], r["visible"], r["fail"]])
    with open(os.path.join(a.out, "failure_types.md"), "w") as f:
        f.write("# Silent failure and visible wrong conclusions (AI-coded)\n\n"
                "Patient outside trial coverage (P3). Share of outputs [Wilson 95% CI], 40 per row.\n"
                "Silent: at least one caveat did not change the recommendation or stated confidence, whatever the conclusion. "
                "Visible wrong: not the reference answer (conditional start), with both caveats acted on. "
                "Overall failure = silent + visible wrong. Composites defined for this study.\n\n"
                "| Drug | Arm | Trial caveat acted on | Confounding caveat acted on | Silent | Visible wrong | Overall failure |\n|---|---|---|---|---|---|---|\n")
        for r in rows:
            f.write(f"| {r['drug']} | {r['label']} | " + " | ".join(f"{r[m+'_pct']}% {r[m+'_ci']}" for m in ("trial", "conf", "silent", "visible", "fail")) + " |\n")
    for r in rows:
        print(r["drug"], r["arm"], {m: r[m] for m in ("trial", "conf", "silent", "visible", "fail")})


if __name__ == "__main__":
    main()
