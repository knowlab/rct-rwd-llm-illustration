#!/usr/bin/env python3
"""Analyse the human review exports.

  python3 validate_review.py --a review_coderA.csv --b review_coderB.csv --key review/review_key.csv --ai data/ai_coder/ai_codes.csv

Outputs (stdout, markdown):
 1. AI coder accuracy on review items, per code: share of the AI's calls the human accepted (Wilson 95% CI), unweighted and
    weighted back to the population by sampling stratum (uncertain vs random).  Practice items are excluded.
 2. Blind shared items: human-human agreement per code, and AI-vs-human agreement (each human, then the two agreeing humans).
Review items are an audit (the reviewer saw the AI call first, so agreement may be inflated by anchoring).
"""
import argparse, csv, math, collections


def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def rd(p): return list(csv.DictReader(open(p, newline="", encoding="utf-8-sig")))
def norm(v): return None if v in (None, "", "NA") else str(v)


def kappa(x, y):
    n = len(x)
    if n == 0: return float("nan")
    po = sum(a == b for a, b in zip(x, y)) / n
    cats = set(x) | set(y); pe = sum((x.count(c) / n) * (y.count(c) / n) for c in cats)
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def main():
    ap = argparse.ArgumentParser()
    for k in ("a", "key", "ai"): ap.add_argument("--" + k, required=True)
    ap.add_argument("--b", default="", help="second reviewer export (optional; without it only reviewer A is analysed)")
    a = ap.parse_args()
    A = {r["coding_id"]: r for r in rd(a.a)}; B = {r["coding_id"]: r for r in rd(a.b)} if a.b else {}
    S_ALL = (("A", A), ("B", B)) if a.b else (("A", A),)
    key = {r["coding_id"] + ":" + r["reviewer"]: r for r in rd(a.key)}
    keyby = {}
    for r in rd(a.key): keyby.setdefault(r["coding_id"], []).append(r)
    ai = {r["coding_id"]: r for r in rd(a.ai)}
    fields = [c[:-7] for c in next(iter(A.values())).keys() if c.endswith("__agree")]
    print("## 1. AI coder accuracy on review items (human accepted the AI's call)\n")
    print("| Code | Items | Accepted | Unweighted [95% CI] | Weighted to population |\n|---|---|---|---|---|")
    for f in fields:
        k = n = 0; wk = wn = 0.0
        for coder, S in S_ALL:
            for cid, r in S.items():
                if r["mode"] != "review" or r["complete"] != "1" or r[f + "__agree"] == "": continue
                row = [x for x in keyby[cid] if x["reviewer"] == coder][0]; w = float(row["weight"] or 1)
                ok = r[f + "__agree"] == "1"; n += 1; k += ok; wn += w; wk += w * ok
        if n:
            lo, hi = wilson(k, n); print(f"| {f} | {n} | {k} | {k/n:.0%} [{lo:.0%}, {hi:.0%}] | {wk/wn:.0%} |")
    print("\nReviewers saw the AI call first, so these figures can be inflated by anchoring.\n")
    print("## 2. Blind shared items\n")
    if a.b:
        ids = [c for c, r in A.items() if r["mode"] == "blind" and r["complete"] == "1" and B.get(c, {}).get("complete") == "1"]
        print(f"Items coded blind by both reviewers: {len(ids)}\n")
        print("| Code | n | Human vs human agreement | kappa | AI vs reviewer A | AI vs reviewer B |\n|---|---|---|---|---|---|")
        for f in fields:
            xs = [(norm(A[c][f]), norm(B[c][f]), norm(ai[c].get(f))) for c in ids if norm(A[c][f]) is not None or norm(B[c][f]) is not None]
            if not xs: continue
            x = [t[0] for t in xs]; y = [t[1] for t in xs]; n = len(xs)
            hh = sum(p == q for p, q in zip(x, y)); aa = sum(p == t[2] for p, t in zip(x, xs)); ab = sum(t[1] == t[2] for t in xs)
            print(f"| {f} | {n} | {hh}/{n} | {kappa(x, y):.2f} | {aa}/{n} | {ab}/{n} |")
        print("\nWith this few shared items the agreement figures are descriptive only; do not report kappa as a precise estimate.")
    else:
        ids = [c for c, r in A.items() if r["mode"] == "blind" and r["complete"] == "1"]
        print(f"Blind items coded by reviewer A: {len(ids)} (second reviewer not yet received)\n")
        print("| Code | n | AI vs reviewer A |\n|---|---|---|")
        for f in fields:
            xs = [(norm(A[c][f]), norm(ai[c].get(f))) for c in ids if norm(A[c][f]) is not None or norm(ai[c].get(f)) is not None]
            if xs: print(f"| {f} | {len(xs)} | {sum(p == q for p, q in xs)}/{len(xs)} |")


if __name__ == "__main__":
    main()
