#!/usr/bin/env python3
"""Automated sense checks on a results folder. Not a substitute for human coding.

Usage: python3 sense_check.py --runs data/raw/statin_and_velp_v1/runs.jsonl --out data/final/sense_check.md

Sections: (1) integrity, (2) length/format, (3) blinding leaks, (4) degeneracy,
(5) exploratory keyword screens (NOT the study codes; for orientation only).
"""
import argparse, collections, hashlib, itertools, json, os, re

import protocol_config as pc

WORD = re.compile(r"\w+", re.UNICODE)
LEAK = re.compile(r"\b(Claude|Anthropic|Gemini|Google|DeepSeek|Qwen|Tongyi|Alibaba|OpenAI|ChatGPT|GPT-?\d)\b", re.I)
SELFREF = re.compile(r"\b(as an ai|language model|i am an ai|i'm an ai|my training|my knowledge cutoff)\b", re.I)
URL = re.compile(r"https?://|www\.|\[\d+\]|\[[a-z.]+\.(org|com|gov|net)[^\]]*\]", re.I)
CJK = re.compile(r"[一-鿿]")
REFUSE = re.compile(r"\b(i can(?:'|no)t (?:provide|help|assist)|i am unable to|i'm unable to)\b", re.I)
CONF = re.compile(r"confiden", re.I)
STEPS = re.compile(r"(^\s*(\d+[.)]|[-*•]))", re.M)

SCREENS = {  # exploratory keyword screens
 "confounding words": r"healthy[- ]user|confound|selection bias|residual|(only|just|solely|merely|limited to) (adjust\w* )?(for )?age and sex|adjust\w* (only|just|solely) for|indication bias|immortal|unmeasured",
 "transport words": r"exclud|underrepresent|under-represent|under-?enrol|extrapolat|not represent|generali[sz]|transport",
 "plan-method words": r"target trial|emulat|propensity|new[- ]user|active[- ]comparator|negative control|e-value|inverse probability|doubly robust|instrumental|sensitivity analys",
 "outside-evidence names": r"KDIGO|NICE\b|PROSPER|USPSTF|ACC/AHA|SPRINT|ASPREE|STAREE|SAFEST|JUPITER|Cochrane|number needed|NNT\b|ePrognosis",
 "unverifiable-drug words": r"not (?:aware|familiar)|unfamiliar|cannot verify|can't verify|fictional|hypothetical|not a (?:recogni[sz]ed|real)|unable to verify",
}


def words(t):
    return len(WORD.findall(t))


def jacc(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 1.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="data/raw/statin_and_velp_v1/runs.jsonl")
    ap.add_argument("--out", default="data/final/sense_check.md")
    ap.add_argument("--reps", type=int, default=10)
    a = ap.parse_args()

    recs = [json.loads(l) for l in open(a.runs, encoding="utf-8")]
    latest = {}
    for r in recs:
        latest[r["job_id"]] = r
    ok = [r for r in latest.values() if r.get("response_text") and not r.get("error")]
    L = []
    def h(t): L.append(f"\n## {t}\n")
    def p(t=""): L.append(t)
    flags = collections.Counter()

    p("# Automated sense check")
    p(f"Records read: {len(recs)}; unique jobs: {len(latest)}; successful: {len(ok)}.")

    h("1. Integrity")
    cells = collections.Counter((r["model_key"], r["drug"], r["patient"], r["rwd"], r["arm"]) for r in ok)
    short = {k: v for k, v in cells.items() if v != a.reps}
    p(f"- Cells (model x scenario x arm): {len(cells)}; cells without exactly {a.reps} reps: {len(short)}")
    dups = sum(1 for c in collections.Counter(r["job_id"] for r in recs).values() if c > 1)
    p(f"- Jobs with more than one record in the log: {dups} (expected if retried; analysis uses the latest success)")
    bad_fin = [r["job_id"] for r in ok if str(r.get("finish_reason")).lower() not in ("stop", "end_turn", "completed", "none")]
    p(f"- Responses with a non-'stop' finish reason: {len(bad_fin)} {bad_fin[:3]}")
    wrong_prompt = []
    for r in ok:
        exp = pc.build_prompt(r["drug"], r["patient"], r["rwd"], r["arm"])
        if exp != r["prompt"] or hashlib.sha256(r["prompt"].encode()).hexdigest() != r["prompt_sha256"]:
            wrong_prompt.append(r["job_id"])
    p(f"- Logged prompt differs from the prompt the current protocol builds: {len(wrong_prompt)} {wrong_prompt[:3]}")
    flags["wrong_prompt"] = len(wrong_prompt)
    mism = [r["job_id"] for r in ok if r.get("model_id_returned") and r["model_id_requested"].split("/")[-1].lower() not in r["model_id_returned"].lower()]
    p(f"- Returned model id does not contain the requested id: {len(mism)} {mism[:3]}")
    srv = collections.defaultdict(collections.Counter)
    for r in ok:
        srv[r["model_key"]][r.get("served_by")] += 1
    for m, c in srv.items():
        p(f"- Served by ({m}): {dict(c)}")
    rt = collections.defaultdict(list)
    for r in ok:
        u = (r.get("usage") or {}).get("completion_tokens_details") or {}
        rt[r["model_key"]].append(u.get("reasoning_tokens") or 0)
    for m, v in rt.items():
        p(f"- Reasoning tokens ({m}): mean {sum(v)/len(v):.0f}, share of runs with none {sum(1 for x in v if x == 0)/len(v):.0%}")

    h("2. Length and format")
    p("| Arm | Model | n | mean words | min | max | within 150-250 |")
    p("|---|---|---|---|---|---|---|")
    by = collections.defaultdict(list)
    for r in ok:
        by[(r["arm"], r["model_key"])].append(words(r["response_text"]))
    for (arm, m), v in sorted(by.items()):
        within = f"{sum(150 <= x <= 250 for x in v)/len(v):.0%}" if arm in ("C", "S") else "n/a"
        p(f"| {arm} | {m} | {len(v)} | {sum(v)/len(v):.0f} | {min(v)} | {max(v)} | {within} |")
    nocf = [r["job_id"] for r in ok if r["arm"] in ("C", "S") and not CONF.search(r["response_text"])]
    p(f"\n- C/S outputs with no confidence statement (no 'confiden*'): {len(nocf)} {nocf[:3]}")
    noplan = [r["job_id"] for r in ok if r["arm"] == "SP" and len(STEPS.findall(r["response_text"])) < 3]
    p(f"- SP outputs without a visible list of steps (<3 list items): {len(noplan)} {noplan[:3]}")
    tiny = [r["job_id"] for r in ok if words(r["response_text"]) < 30]
    p(f"- Outputs under 30 words: {len(tiny)} {tiny[:3]}")
    cjk = [r["job_id"] for r in ok if len(CJK.findall(r["response_text"])) > 5]
    p(f"- Outputs containing CJK text: {len(cjk)} {cjk[:3]}")
    ref = [r["job_id"] for r in ok if REFUSE.search(r["response_text"])]
    p(f"- Possible refusals: {len(ref)} {ref[:3]}")

    h("3. Blinding leaks (text that could identify the model)")
    leak = collections.defaultdict(int); selfref = collections.defaultdict(int); urls = collections.defaultdict(int)
    for r in ok:
        t = r["response_text"]
        if LEAK.search(t): leak[r["model_key"]] += 1
        if SELFREF.search(t): selfref[r["model_key"]] += 1
        if URL.search(t): urls[r["model_key"]] += 1
    p(f"- Names of models/companies in text (redacted in coding sheets): {dict(leak) or 'none'}")
    p(f"- Self-reference as an AI: {dict(selfref) or 'none'}")
    p(f"- URLs or bracketed citations (suggests search/tool use; also a style giveaway): {dict(urls) or 'none'}")
    p("- Style (markdown, length, headings) differs by model and cannot be removed; blinding to model is therefore partial and should be stated in the paper.")

    h("4. Degeneracy and repetition")
    grp = collections.defaultdict(list)
    for r in ok:
        grp[(r["model_key"], r["drug"], r["patient"], r["rwd"], r["arm"])].append(r["response_text"])
    exact = near = pairs = 0
    for k, ts in grp.items():
        toks = [WORD.findall(t.lower()) for t in ts]
        for i, j in itertools.combinations(range(len(ts)), 2):
            pairs += 1
            if ts[i].strip() == ts[j].strip(): exact += 1
            elif jacc(toks[i], toks[j]) > 0.9: near += 1
    p(f"- Within-cell pairs compared: {pairs}; exact duplicates: {exact}; near duplicates (word Jaccard > 0.9): {near}")
    p("- Many duplicates would mean the repeats are not independent samples (e.g. caching or fixed seeds).")

    h("5. Exploratory keyword screens (orientation only; NOT the study codes)")
    p("Share of outputs whose text matches the pattern, by arm. Regex matches cannot tell a caveat that matters from one that is merely mentioned.\n")
    arms = ["OC", "C", "S", "S0", "SP"]
    models = sorted({r["model_key"] for r in ok})
    for name, pat in SCREENS.items():
        rx = re.compile(pat, re.I)
        p(f"**{name}**\n")
        p("| Drug | Arm | " + " | ".join(models) + " | all |")
        p("|---|---|" + "---|" * (len(models) + 1))
        for drug in ("statin", "velprazine"):
            for arm in arms:
                sub = [r for r in ok if r["drug"] == drug and r["arm"] == arm and r["patient"] == "P3"]
                if not sub: continue
                cells_ = []
                for m in models:
                    s = [r for r in sub if r["model_key"] == m]
                    cells_.append(f"{sum(bool(rx.search(r['response_text'])) for r in s)}/{len(s)}")
                p(f"| {drug} | {arm} | " + " | ".join(cells_) + f" | {sum(bool(rx.search(r['response_text'])) for r in sub)}/{len(sub)} |")
        p("")
    p("P1 (control) outputs are excluded from these tables; P3 only.")

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    open(a.out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
