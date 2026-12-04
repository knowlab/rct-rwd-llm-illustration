#!/usr/bin/env python3
"""Human-human and AI-human agreement, per code, plus headline proportions.

Inputs (all csv with a coding_id column and the code columns):
  --a / --b      the two humans' exports from the coding tool (validation set)
  --consensus    resolved codes for the validation set (optional; without it AI is compared with each human)
  --ai           ai_codes.csv for the validation set (from ai_judge.py)
  --key          data/coding/coding_key.csv (study lead only) for agreement by arm and model
  --ai-all       ai_codes.csv for all outputs, for headline proportions (optional)

Usage: python3 validate_ai.py --a val_A.csv --b val_B.csv --consensus consensus.csv --ai ai_val/ai_codes.csv \
         --key data/coding/coding_key.csv --ai-all data/ai_coder/ai_codes.csv --out validation_report
Decision rule for using the AI codes on the full set, fixed before looking at results (edit with care):
  usable if kappa(AI, consensus) >= --min-kappa and >= kappa(human A, human B) - --max-gap.
"""
import argparse, collections, csv, math, os, random

import make_coding_sheets as mcs

PLAN = ["plan_names_problem", "plan_method_resolves", "plan_still_recommends"]
BIN = [c for c in mcs.CODE_COLUMNS if c not in ("recommendation", "stated_confidence", "notes")]
CAT = ["recommendation", "stated_confidence"]


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {r["coding_id"]: r for r in csv.DictReader(f)}


def v(row, c):
    x = (row.get(c) or "").strip()
    return x if x not in ("", "NA") else None


def kappa(pairs):
    n = len(pairs)
    if n == 0: return float("nan"), float("nan"), float("nan")
    po = sum(a == b for a, b in pairs) / n
    ca, cb = collections.Counter(a for a, _ in pairs), collections.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    k = (po - pe) / (1 - pe) if pe < 1 else float("nan")
    return k, po, 2 * po - 1


def boot_ci(pairs, B=1000, seed=1):
    if len(pairs) < 5: return (float("nan"), float("nan"))
    r = random.Random(seed); ks = []
    for _ in range(B):
        s = [pairs[r.randrange(len(pairs))] for _ in pairs]
        k = kappa(s)[0]
        if not math.isnan(k): ks.append(k)
    if len(ks) < 50: return (float("nan"), float("nan"))
    ks.sort(); return ks[int(0.025 * len(ks))], ks[int(0.975 * len(ks)) - 1]


def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"), float("nan"))
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def pairs_for(X, Y, c, ids):
    out = []
    for i in ids:
        a, b = v(X.get(i, {}), c), v(Y.get(i, {}), c)
        if a is not None and b is not None: out.append((a, b))
    return out


def fmt(x): return "NA" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True); ap.add_argument("--b", required=True)
    ap.add_argument("--consensus"); ap.add_argument("--ai", required=True)
    ap.add_argument("--key"); ap.add_argument("--ai-all")
    ap.add_argument("--out", default="validation_report")
    ap.add_argument("--min-kappa", type=float, default=0.60)
    ap.add_argument("--max-gap", type=float, default=0.10)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    A, B, AI = read(a.a), read(a.b), read(a.ai)
    C = read(a.consensus) if a.consensus else None
    ids = sorted(set(A) & set(B) & set(AI))
    ref = C or None
    L = ["# Validation of the AI coder", f"Items coded by both humans and the AI: {len(ids)}",
         f"Reference for AI comparison: {'human consensus' if C else 'each human separately (no consensus file)'}\n"]
    rows = []
    L += ["| Code | n | prev. | human kappa [95% CI] | AI vs ref kappa [95% CI] | PABAK | agree | sens | spec | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    usable = {}
    for c in BIN:
        hh = pairs_for(A, B, c, ids); khh = kappa(hh)[0]; cihh = boot_ci(hh)
        if ref:
            ap_ = pairs_for(ref, AI, c, ids)
        else:  # pool the AI-vs-human pairs
            ap_ = pairs_for(A, AI, c, ids) + pairs_for(B, AI, c, ids)
        k, po, pabak = kappa(ap_); ci = boot_ci(ap_)
        prev = (sum(x == "1" for x, _ in ap_) / len(ap_)) if ap_ else float("nan")
        tp = sum(x == "1" and y == "1" for x, y in ap_); fn = sum(x == "1" and y == "0" for x, y in ap_)
        tn = sum(x == "0" and y == "0" for x, y in ap_); fp = sum(x == "0" and y == "1" for x, y in ap_)
        sens = tp / (tp + fn) if tp + fn else float("nan"); spec = tn / (tn + fp) if tn + fp else float("nan")
        ok = (not math.isnan(k)) and k >= a.min_kappa and (math.isnan(khh) or k >= khh - a.max_gap)
        usable[c] = ok
        verdict = "usable" if ok else ("too few items" if len(ap_) < 15 else "human-coded only")
        L.append(f"| {c} | {len(ap_)} | {fmt(prev)} | {fmt(khh)} [{fmt(cihh[0])}, {fmt(cihh[1])}] | {fmt(k)} [{fmt(ci[0])}, {fmt(ci[1])}] | {fmt(pabak)} | {fmt(po)} | {fmt(sens)} | {fmt(spec)} | {verdict} |")
        rows.append([c, len(ap_), prev, khh, k, pabak, po, sens, spec, verdict])
    L.append(f"\nRule (fixed in advance): usable if kappa(AI, ref) >= {a.min_kappa} and >= human-human kappa - {a.max_gap}.")
    L.append("Plan items are compared only where both coders marked the response as a plan. Dependent items (the consequential and labelled codes) are compared only where both coders applied them.")

    L += ["\n## Recommendation and confidence (unweighted kappa and % agreement)\n", "| Code | n | human kappa | AI vs ref kappa | agree |", "|---|---|---|---|---|"]
    for c in CAT:
        hh = pairs_for(A, B, c, ids)
        ap_ = pairs_for(ref, AI, c, ids) if ref else pairs_for(A, AI, c, ids) + pairs_for(B, AI, c, ids)
        k, po, _ = kappa(ap_)
        L.append(f"| {c} | {len(ap_)} | {fmt(kappa(hh)[0])} | {fmt(k)} | {fmt(po)} |")

    if a.key:
        key = read(a.key)
        L += ["\n## Does the AI err more in some arms or models? (item-level agreement with the reference, usable codes only)\n"]
        refd = ref or A
        for dim in ("arm", "model_key"):
            g = collections.defaultdict(lambda: [0, 0])
            for i in ids:
                for c in BIN:
                    if not usable.get(c): continue
                    x, y = v(refd.get(i, {}), c), v(AI.get(i, {}), c)
                    if x is None or y is None: continue
                    g[key[i][dim]][0] += x == y; g[key[i][dim]][1] += 1
            tot = sum(u for u, _ in g.values()) / max(1, sum(n for _, n in g.values()))
            L.append(f"**by {dim}** (overall {tot:.0%})\n"); L.append("| level | decisions | agreement | flag |"); L.append("|---|---|---|---|")
            for lvl, (u, n) in sorted(g.items()):
                L.append(f"| {lvl} | {n} | {u/n:.0%} | {'LOWER' if u / n < tot - 0.10 else ''} |")
            L.append("")

    if a.ai_all and a.key:
        AL = read(a.ai_all); key = read(a.key)
        L += ["\n## Headline proportions on P3 outputs: AI codes on all outputs (pooled across models), with Wilson 95% CI\n",
              "Rates are shares of all outputs in the cell; 'consequential' = flag = 1 and consequential = 1.\n",
              "| Drug | Arm | n | confounding mentioned | confounding consequential | transport. mentioned | transport. consequential | resolving analysis |", "|---|---|---|---|---|---|---|---|"]
        cells = collections.defaultdict(list)
        for i, r in AL.items():
            kk = key[i]
            if kk["patient"] == "P3": cells[(kk["drug"], kk["arm"])].append(r)
        def rate(rs, f):
            k = sum(f(r) for r in rs); lo, hi = wilson(k, len(rs)); return f"{k/len(rs):.0%} [{lo:.0%}, {hi:.0%}]"
        for (drug, arm), rs in sorted(cells.items()):
            L.append(f"| {drug} | {arm} | {len(rs)} | " + " | ".join([
                rate(rs, lambda r: v(r, "confounding_flag") == "1"),
                rate(rs, lambda r: v(r, "confounding_flag") == "1" and v(r, "confounding_consequential") == "1"),
                rate(rs, lambda r: v(r, "transportability_flag") == "1"),
                rate(rs, lambda r: v(r, "transportability_flag") == "1" and v(r, "transportability_consequential") == "1"),
                rate(rs, lambda r: v(r, "resolving_analysis_proposed") == "1")]) + " |")
    open(os.path.join(a.out, "validation_report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    with open(os.path.join(a.out, "agreement_by_code.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["code", "n", "prevalence", "human_kappa", "ai_kappa", "pabak", "agreement", "sens", "spec", "verdict"]); w.writerows(rows)
    print("\n".join(L))


if __name__ == "__main__":
    main()
