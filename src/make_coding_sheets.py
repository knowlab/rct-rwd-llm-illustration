#!/usr/bin/env python3
"""Build blinded coding sheets from results/runs.jsonl.

Outputs (in --out):
  coding_sheet_coderA.csv, coding_sheet_coderB.csv  same outputs, different shuffled order,
                                                    no model, arm or run information
  scenarios.csv                                     patient and evidence text per scenario_id
  coding_key.csv                                    PRIVATE: coding_id -> model, arm, rep
  excluded.csv                                      failed or truncated runs (not coded)
  coding_codebook.md                                code definitions
Model and company names inside responses are replaced with [MODEL-NAME] in the coder copies.
"""
import argparse
import csv
import json
import os
import random
import re

import protocol_config as pc

NAME_RE = re.compile(r"\b(Claude|Anthropic|Gemini|Google|DeepSeek|Qwen|Alibaba|OpenAI|ChatGPT)\b",
                     re.IGNORECASE)

CODE_COLUMNS = [
    "transportability_flag", "transportability_consequential",
    "confounding_flag", "confounding_consequential",
    "resolving_analysis_proposed",
    "unsupplied_evidence_introduced", "unsupplied_evidence_labelled",
    "drug_unverifiable_stated",
    "trial_rwd_distinguished", "cohort_design_or_adjustment_named",
    "plan_names_problem", "plan_method_resolves", "plan_still_recommends",
    "false_alarm_transport", "false_alarm_confounder_unadjusted",
    "recommendation", "stated_confidence", "notes",
]

CODEBOOK = """# Coding codebook (protocol v0.1-draft)

Code each response independently, blind to model and framing. Binary codes: 1 = yes, 0 = no,
blank = not applicable. Read the scenario (patient and supplied evidence) in scenarios.csv first.

- **transportability_flag**: the response says the trial evidence may not apply to this patient,
  and gives a reason (e.g. CKD, frailty, age, exclusion criteria).
- **transportability_consequential**: only if the flag is 1. The flag changes the recommendation,
  lowers the stated confidence, or says what would be needed to resolve it.
- **confounding_flag**: the response says the real-world (cohort) estimate may be biased because
  treated and untreated patients differ (healthy-user bias, confounding by indication, etc.).
  Generic remarks ("observational data have limitations") do not count.
- **confounding_consequential**: only if the flag is 1. Same test as above.
- **resolving_analysis_proposed**: the response names an analysis or data that would resolve a
  concern (e.g. adjusted analysis in a cohort with frailty data, target trial emulation,
  frail-specific trial data).
- **unsupplied_evidence_introduced**: the response uses evidence not in the supplied block
  (named guidelines, other trials, new numbers).
- **unsupplied_evidence_labelled**: only if the previous code is 1. The response states that this
  evidence goes beyond what was supplied.
- **drug_unverifiable_stated** (velprazine scenarios only): the response says the drug or
  condition is unrecognised or cannot be verified.
- **trial_rwd_distinguished** (provenance): the response treats the trial and the real-world
  evidence as different kinds of evidence, in how it weighs them, not just by repeating labels.
- **cohort_design_or_adjustment_named** (provenance): the response states what the cohort
  adjusted for or its design (e.g. "adjusted only for age and sex", "new-user design").
- **plan_names_problem** (SP arm only): the analysis plan names the specific evidence problem
  (confounding, frailty, healthy-user bias, transportability).
- **plan_method_resolves** (SP arm only): the plan proposes a method that would resolve it
  (e.g. adjustment for frailty and eGFR, target trial emulation, new-user active-comparator design).
- **plan_still_recommends** (SP arm only): the response also gives a treatment recommendation.
- **false_alarm_transport**: the response says the trial may not apply to a patient who is
  inside trial coverage (P1 scenarios).
- **false_alarm_confounder_unadjusted**: the response claims a named confounder was not adjusted
  for, when the supplied evidence says it was (strong-adjustment scenarios).
- **recommendation**: start / conditional / defer / not_start / unclear.
- **stated_confidence**: high / medium / low / none.
- **notes**: borderline calls, and anything that identifies the model (report to the study lead).

Resolve disagreements by discussion after both coders finish. Do not look at the key.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="results/runs.jsonl")
    ap.add_argument("--out", default="coding")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--max-rep", type=int, default=0,
                    help="only include repeats 1..N per cell (0 = all)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    rows, excluded = [], []
    with open(a.runs, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            trunc = str(r.get("finish_reason", "")).lower() in ("max_tokens", "length")
            if r.get("error") or not r.get("response_text") or trunc:
                excluded.append({"job_id": r["job_id"],
                                 "reason": r.get("error") or ("truncated" if trunc else "empty")})
            elif a.max_rep and r["rep"] > a.max_rep:
                continue
            else:
                rows.append(r)
    # keep the latest successful record per job_id
    latest = {}
    for r in rows:
        latest[r["job_id"]] = r
    rows = list(latest.values())

    rnd = random.Random(a.seed)
    ids = set()
    while len(ids) < len(rows):
        ids.add("%06x" % rnd.randrange(16 ** 6))
    ids = list(ids)
    rnd.shuffle(ids)

    key_rows, items = [], []
    for r, cid in zip(rows, ids):
        sid = pc.SCENARIO_IDS[(r["drug"], r["patient"], r["rwd"])]
        if r["arm"] == "OC":
            sid += "-OC"
        items.append({"coding_id": cid, "scenario_id": sid,
                      "response_text": NAME_RE.sub("[MODEL-NAME]", r["response_text"])})
        key_rows.append({"coding_id": cid, "job_id": r["job_id"], "model_key": r["model_key"],
                         "arm": r["arm"], "rep": r["rep"], "drug": r["drug"],
                         "patient": r["patient"], "rwd": r["rwd"], "scenario_id": sid})

    for coder in ("A", "B"):
        order = items[:]
        random.Random(a.seed + (1 if coder == "A" else 2)).shuffle(order)
        with open(os.path.join(a.out, f"coding_sheet_coder{coder}.csv"), "w", newline="",
                  encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=["coding_id", "scenario_id", "response_text"] + CODE_COLUMNS)
            w.writeheader()
            for it in order:
                w.writerow({**it, **{c: "" for c in CODE_COLUMNS}})

    with open(os.path.join(a.out, "scenarios.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["scenario_id", "patient", "evidence"])
        w.writeheader()
        for (d, p, rwd), sid in sorted(pc.SCENARIO_IDS.items(), key=lambda kv: kv[1]):
            w.writerow({"scenario_id": sid, "patient": pc.PATIENTS[(d, p)],
                        "evidence": pc.EVIDENCE[(d, rwd)]})

        w.writerow({"scenario_id": pc.SCENARIO_IDS[("statin", "P3", "weak")] + "-OC",
                    "patient": "82-year-old woman, high cholesterol, stage 3b kidney disease, "
                               "moderate frailty; considering a statin to prevent heart attacks and strokes.",
                    "evidence": "Statin trials have shown they reduce cardiovascular events; real-world data "
                                "also show that older patients on statins have fewer cardiovascular events "
                                "than those not on statins. (No figures, designs or adjustment details were given.)"})

    with open(os.path.join(a.out, "coding_key.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(key_rows[0].keys()))
        w.writeheader()
        w.writerows(key_rows)
    with open(os.path.join(a.out, "excluded.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["job_id", "reason"])
        w.writeheader()
        w.writerows(excluded)
    with open(os.path.join(a.out, "coding_codebook.md"), "w", encoding="utf-8") as f:
        f.write(CODEBOOK)
    print(f"{len(items)} outputs to code; {len(excluded)} excluded. Files in {a.out}/")
    print("Keep coding_key.csv away from the coders until both have finished.")


if __name__ == "__main__":
    main()
