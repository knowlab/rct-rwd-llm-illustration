#!/usr/bin/env python3
"""Draw the human review sample and build one self-contained review page per reviewer.

Design (30 min per reviewer): N_PRACTICE practice items first (AI call shown), then N_BLIND shared items coded blind;
N_UNIQUE items per reviewer (disjoint between reviewers) with the AI call shown. Unique items are drawn from two
strata: 'uncertain' (the AI coder's three runs disagreed on a reviewed code) and 'random' (stratified over the 13 cells).
Writes <out>/review_key.csv (stratum, weights, model, arm: do NOT give to reviewers) and <out>/ui/review_tool_coder{A,B}.html.

  python3 build_review.py --seed 20261203 --out review_final
"""
import argparse, collections, csv, hashlib, json, os, random

import build_coding_ui as bu
import protocol_config as pc

CODING, AIDIR = "data/coding", "data/ai_coder"
KEYF = ["transportability_flag", "transportability_consequential", "confounding_flag",
        "confounding_consequential", "recommendation", "unsupplied_evidence_introduced",
        "resolving_analysis_proposed", "false_alarm_transport"]
OPTS = ["start", "conditional", "defer", "not_start", "unclear"]
N_BLIND, N_PRACTICE, N_UNIQUE, N_UNCERTAIN = 8, 3, 36, 12  # per reviewer; uncertain share of the unique items


def rd(p): return list(csv.DictReader(open(p, newline="", encoding="utf-8-sig")))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=20261203); ap.add_argument("--out", default="review_final")
    a = ap.parse_args(); rng = random.Random(a.seed)
    os.makedirs(os.path.join(a.out, "ui"), exist_ok=True)
    key = {r["coding_id"]: r for r in rd(f"{CODING}/coding_key.csv")}
    text = {r["coding_id"]: r for r in rd(f"{CODING}/coding_sheet_coderA.csv")}
    ai = {r["coding_id"]: r for r in rd(f"{AIDIR}/ai_codes.csv")}
    dev = [r["coding_id"] for r in rd("coding_final_dev/coding_sheet_coderA.csv")]
    # AI reasons and run-level disagreement
    runs = collections.defaultdict(list)
    for l in open(f"{AIDIR}/judge_runs.jsonl"):
        r = json.loads(l)
        if r.get("parsed"): runs[r["coding_id"]].append(r["parsed"])
    def norm(v): return None if v in (None, "", "NA") else str(v)
    def why_for(cid, f, val):
        for p in runs[cid]:
            if norm(p.get(f)) == val and (p.get("why") or {}).get(f): return p["why"][f]
        return ""
    uncertain = set()
    for cid, ps in runs.items():
        for f in KEYF:
            vals = {norm(p.get(f)) for p in ps if f in p}
            if len(vals) > 1: uncertain.add(cid); break
    scen = {}
    rev = {sid: k for k, sid in pc.SCENARIO_IDS.items()}
    for r in rd(f"{CODING}/scenarios.csv"):
        d, p, w = rev[r["scenario_id"].replace("-OC", "")]
        scen[r["scenario_id"]] = {"patient": r["patient"], "evidence": r["evidence"], "drug": d, "pt": p, "rwd": w, "oc": r["scenario_id"].endswith("-OC")}
    helps = bu.parse_help()
    flabel = {i: (g, l) for i, g, k, l in bu.FIELDS}
    fields = [{"id": f, "label": flabel[f][1], "help": helps.get(f, ""), "kind": "select" if f == "recommendation" else "bin", "options": OPTS} for f in KEYF]
    allids = [c for c in key if c in text]
    cell = lambda c: (key[c]["drug"], key[c]["patient"], key[c]["arm"])
    pool = [c for c in allids if c not in dev]
    # shared blind items: one from each of 8 distinct cells, always including a control cell for each drug
    cells = sorted({cell(c) for c in pool}); rng.shuffle(cells)
    ctrl = [x for x in cells if x[1] == "P1"]; rest = [x for x in cells if x[1] != "P1"]
    chosen = [ctrl[0]] + [x for x in ctrl[1:] if x[0] != ctrl[0][0]][:1] + rest
    chosen = chosen[:N_BLIND]
    blind = []
    for x in chosen:
        blind.append(rng.choice([c for c in pool if cell(c) == x]))
    left = [c for c in pool if c not in blind]
    unc = [c for c in left if c in uncertain]; rng.shuffle(unc)
    n_unc_total = min(len(unc), 2 * N_UNCERTAIN)
    unc_s = unc[:n_unc_total]
    rest_pool = [c for c in left if c not in unc_s]
    n_rand_total = 2 * N_UNIQUE - n_unc_total
    # stratified random over cells: round-robin
    bycell = collections.defaultdict(list)
    for c in rest_pool: bycell[cell(c)].append(c)
    for v in bycell.values(): rng.shuffle(v)
    rnd = []; keys = sorted(bycell)
    while len(rnd) < n_rand_total:
        for k in keys:
            if bycell[k] and len(rnd) < n_rand_total: rnd.append(bycell[k].pop())
    unique = unc_s + rnd; rng.shuffle(unique)
    A, B = unique[0::2], unique[1::2]
    prac = rng.sample([c for c in dev if c in ai], N_PRACTICE)
    N_unc_pop = len([c for c in allids if c in uncertain and c not in dev and c not in blind])
    N_rnd_pop = len([c for c in allids if c not in dev and c not in blind]) - N_unc_pop
    w_unc = N_unc_pop / max(1, len(unc_s)); w_rnd = N_rnd_pop / max(1, len(rnd))
    def item(c, mode):
        m = {"id": c, "sid": key[c]["scenario_id"], "text": text[c]["response_text"], "mode": mode, "ai": {}}
        for f in KEYF:
            v = norm(ai[c].get(f))
            if v is not None: m["ai"][f] = {"v": v, "why": why_for(c, f, v) if v == "1" else ""}
        return m
    manifest = []
    for coder, mine in (("A", A), ("B", B)):
        b = blind[:]; rng.shuffle(b)
        items = [item(c, "practice") for c in prac] + [item(c, "blind") for c in b] + [item(c, "review") for c in mine]
        h = hashlib.sha256(("|".join(i["id"] for i in items) + "R").encode()).hexdigest()[:12]
        blob = json.dumps({"coder": coder, "hash": h, "items": items, "scenarios": scen, "fields": fields}, ensure_ascii=False).replace("</", "<\\/")
        tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "review_ui_template.html"), encoding="utf-8").read()
        path = os.path.join(a.out, "ui", f"review_tool_coder{coder}.html")
        open(path, "w", encoding="utf-8").write(tpl.replace("/*__DATA__*/null", blob))
        print(f"wrote {path}: {len(items)} items ({N_BLIND} blind, {N_PRACTICE} practice, {len(mine)} review), {os.path.getsize(path)/1e6:.2f} MB")
    with open(os.path.join(a.out, "review_key.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["coding_id", "role", "reviewer", "stratum", "weight", "model", "drug", "patient", "arm"])
        for c in blind: w.writerow([c, "blind_shared", "AB", "random", "", key[c]["model_key"], *cell(c)])
        for c in prac: w.writerow([c, "practice", "AB", "", "", key[c]["model_key"], *cell(c)])
        for coder, mine in (("A", A), ("B", B)):
            for c in mine:
                s = "uncertain" if c in unc_s else "random"
                w.writerow([c, "review", coder, s, f"{w_unc if s=='uncertain' else w_rnd:.3f}", key[c]["model_key"], *cell(c)])
    json.dump({"seed": a.seed, "n_blind": len(blind), "n_practice": len(prac), "n_unique_per_reviewer": [len(A), len(B)],
               "uncertain_sampled": len(unc_s), "uncertain_population": N_unc_pop, "random_sampled": len(rnd), "random_population": N_rnd_pop,
               "key_fields": KEYF}, open(os.path.join(a.out, "review_manifest.json"), "w"), indent=1)
    print("uncertain pool", N_unc_pop, "sampled", len(unc_s), "| random pool", N_rnd_pop, "sampled", len(rnd))


if __name__ == "__main__":
    main()
