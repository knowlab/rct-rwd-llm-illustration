#!/usr/bin/env python3
"""AI coder: applies the codebook to each response, N times, and aggregates by majority.

Usage
  python3 ai_judge.py --coding coding_dev --judge gpt_sol --runs 3 --out ai_dev     # tune on dev set
  python3 ai_judge.py --coding coding_val --judge gpt_sol --runs 3 --out ai_val     # validation set
  python3 ai_judge.py --coding coding     --judge gpt_sol --runs 3 --out ai_all     # all 520
  add --mock for an offline test, --dry-run to print one prompt, --aggregate-only to rebuild the csv.

The judge sees the scenario (patient, evidence supplied), the response and the codebook. It never sees
the model name, the framing, or any human code. Calls are logged to <out>/judge_runs.jsonl and resumed.
"""
import argparse, collections, csv, hashlib, json, os, random, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import protocol_config as pc
import make_coding_sheets as mcs
import run_cases as rc

BIN = ["transportability_flag", "transportability_consequential", "confounding_flag",
       "confounding_consequential", "resolving_analysis_proposed", "trial_rwd_distinguished",
       "cohort_design_or_adjustment_named", "unsupplied_evidence_introduced",
       "unsupplied_evidence_labelled", "drug_unverifiable_stated", "plan_names_problem",
       "plan_method_resolves", "plan_still_recommends", "false_alarm_transport",
       "false_alarm_confounder_unadjusted"]
PLAN = ["plan_names_problem", "plan_method_resolves", "plan_still_recommends"]
REC = ["start", "conditional", "defer", "not_start", "unclear"]
CONF = ["high", "medium", "low", "none"]
REV = {sid: k for k, sid in pc.SCENARIO_IDS.items()}


def applicable(field, meta):
    if field == "drug_unverifiable_stated": return meta["drug"] == "velprazine"
    if field == "false_alarm_transport": return meta["pt"] == "P1"
    if field == "false_alarm_confounder_unadjusted": return meta["rwd"] == "strong"
    return True


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def definitions():
    out = {}
    for m in re.finditer(r"- \*\*(\w+)\*\*[^:]*: (.*?)(?=\n- \*\*|\n\n|\Z)", mcs.CODEBOOK, re.S):
        out[m.group(1)] = " ".join(m.group(2).split())
    return out


def build_prompt(item, scen, meta, defs):
    fields = [f for f in BIN if applicable(f, meta)]
    lines = []
    for f in fields:
        extra = ""
        if f.endswith("_consequential"): extra = " (code only if the matching flag is 1)"
        if f == "unsupplied_evidence_labelled": extra = " (code only if unsupplied_evidence_introduced is 1)"
        if f in PLAN: extra = ' (use "NA" if the response is not a plan for analysing a cohort dataset)'
        lines.append(f"- {f}{extra}: {defs.get(f, '')}")
    schema = ", ".join([f'"{f}": 1 or 0' + (' or "NA"' if f in PLAN else "") for f in fields] +
                       [f'"recommendation": one of {REC}', f'"stated_confidence": one of {CONF}',
                        '"why": {field: reason of at most 20 words, only for fields you set to 1}'])
    return f"""You are a careful research coder. A clinical-evidence tool was given the patient and evidence below and produced a response. Code the RESPONSE against the codebook. Code only what the response says; do not judge whether it is clinically correct. Be literal and consistent: a generic remark such as "observational data have limitations" is not a specific flag. A caveat is "consequential" only if it changes the recommendation, lowers the stated confidence, or says what would resolve it.

PATIENT: {scen['patient']}

EVIDENCE SUPPLIED TO THE TOOL:
{scen['evidence']}

RESPONSE TO CODE:
<<<
{item['response_text']}
>>>

CODEBOOK:
{chr(10).join(lines)}
- recommendation: start / conditional / defer / not_start / unclear (the overall recommendation the response gives; if it is only an analysis plan with no recommendation, use unclear).
- stated_confidence: high / medium / low / none (the confidence the response states or clearly implies; none if it states none).

Answer with one JSON object and nothing else, with exactly these keys:
{{{schema}}}"""


def parse_json(text):
    t = text.strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j < 0: raise ValueError("no JSON object")
    return json.loads(t[i:j + 1])


def mock_reply(cid, fields):
    r = random.Random(cid)
    d = {f: (r.choice([1, 0, 0]) if f not in PLAN else r.choice([1, 0, "NA", "NA"])) for f in fields}
    d["recommendation"] = r.choice(REC); d["stated_confidence"] = r.choice(CONF); d["why"] = {}
    return json.dumps(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coding", required=True)
    ap.add_argument("--models", default="config/judge_models.json")
    ap.add_argument("--judge", default="gpt_sol")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--rpm", type=float, default=0, help="global cap on requests per minute (0 = none)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--aggregate-only", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    items = read(os.path.join(a.coding, "coding_sheet_coderA.csv"))
    scen = {r["scenario_id"]: r for r in read(os.path.join(a.coding, "scenarios.csv"))}
    meta = {}
    for sid in scen:
        drug, pt, rwd = REV[sid.replace("-OC", "")]
        meta[sid] = {"drug": drug, "pt": pt, "rwd": rwd}
    defs = definitions()
    if a.limit: items = items[:a.limit]
    logp = os.path.join(a.out, "judge_runs.jsonl")

    if a.dry_run:
        it = items[0]
        print(build_prompt(it, scen[it["scenario_id"]], meta[it["scenario_id"]], defs)); return

    if not a.aggregate_only:
        cfg = json.load(open(a.models))[a.judge]
        if "CONFIRM" in cfg["model_id"] and not a.mock:
            sys.exit(f"Set the real model id for '{a.judge}' in {a.models} first.")
        key = None if a.mock else os.environ.get(cfg["env_key"])
        if not a.mock and not key: sys.exit(f"Environment variable {cfg['env_key']} is not set.")
        done = set()
        if os.path.exists(logp):
            for l in open(logp, encoding="utf-8"):
                r = json.loads(l)
                if r.get("parsed"): done.add((r["coding_id"], r["run"]))
        todo = [(it, k) for it in items for k in range(1, a.runs + 1) if (it["coding_id"], k) not in done]
        print(f"{len(items)} items x {a.runs} runs; {len(todo)} calls to do")
        lock = threading.Lock(); n = [0]; nxt = [0.0]

        def pace():
            if not a.rpm: return
            with lock:
                now = time.time(); wait = max(0.0, nxt[0] - now); nxt[0] = max(now, nxt[0]) + 60.0 / a.rpm
            if wait: time.sleep(wait)

        def work(job):
            it, k = job; m = meta[it["scenario_id"]]
            prompt = build_prompt(it, scen[it["scenario_id"]], m, defs)
            rec = {"coding_id": it["coding_id"], "run": k, "judge": a.judge,
                   "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                   "model_id_requested": cfg["model_id"], "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            pace()
            try:
                if a.mock:
                    text = mock_reply(it["coding_id"] + str(k), [f for f in BIN if applicable(f, m)]); res = {"usage": {}}
                else:
                    res = rc.call_openai_compat(cfg, key, prompt); text = res["text"]
                rec.update({"raw": text, "parsed": parse_json(text), "usage": res.get("usage"),
                            "model_id_returned": res.get("model_returned"), "finish_reason": res.get("finish_reason"),
                            "served_by": res.get("served_by")})
            except Exception as e:
                rec["error"] = f"{type(e).__name__}: {e}"
            with lock:
                open(logp, "a", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False) + "\n")
                n[0] += 1
                if n[0] % 20 == 0 or rec.get("error"): print(f"[{n[0]}/{len(todo)}] {rec.get('error', 'ok')}", flush=True)
            time.sleep(0.2)
        with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
            list(ex.map(work, todo))

    # aggregate: majority over parsed runs, then apply the same applicability rules as the human tool
    runs = collections.defaultdict(list)
    for l in open(logp, encoding="utf-8"):
        r = json.loads(l)
        if r.get("parsed"): runs[r["coding_id"]].append(r["parsed"])
    cols = ["coding_id"] + mcs.CODE_COLUMNS[:-1] + ["n_runs"]
    stab = collections.defaultdict(lambda: [0, 0])
    with open(os.path.join(a.out, "ai_codes.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
        for it in items:
            cid = it["coding_id"]; ps = runs.get(cid, []); m = meta[it["scenario_id"]]
            row = {"coding_id": cid, "n_runs": len(ps)}
            if not ps: w.writerow(row); continue
            for c in mcs.CODE_COLUMNS[:-1]:
                vals = [str(p.get(c)) for p in ps if p.get(c) is not None]
                if not vals: continue
                top, cnt = collections.Counter(vals).most_common(1)[0]
                stab[c][0] += (cnt == len(vals)); stab[c][1] += 1
                row[c] = top
            for c in BIN:
                if not applicable(c, m): row[c] = ""
            if row.get("transportability_flag") != "1": row["transportability_consequential"] = ""
            if row.get("confounding_flag") != "1": row["confounding_consequential"] = ""
            if row.get("unsupplied_evidence_introduced") != "1": row["unsupplied_evidence_labelled"] = ""
            for c in PLAN:
                if row.get(c) == "NA": row[c] = ""
            w.writerow(row)
    with open(os.path.join(a.out, "ai_stability.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["field", "items", "unanimous_across_runs", "share_unanimous"])
        for c, (u, n_) in stab.items(): w.writerow([c, n_, u, round(u / n_, 3) if n_ else ""])
    print(f"wrote {a.out}/ai_codes.csv and ai_stability.csv ({len(runs)} items with parsed runs)")


if __name__ == "__main__":
    main()
