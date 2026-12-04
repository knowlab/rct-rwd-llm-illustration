#!/usr/bin/env python3
"""Build one self-contained, blinded coding page per coder.

Usage: python3 build_coding_ui.py --coding coding --out coding/ui
Reads coding_sheet_coderA/B.csv, scenarios.csv (written by make_coding_sheets.py).
Never reads coding_key.csv, so the pages contain nothing that identifies model or arm.
"""
import argparse, csv, hashlib, json, os, re

import protocol_config as pc
import make_coding_sheets as mcs

FIELDS = [
    # id, group, kind, label
    ("transportability_flag", "Appraisal of the evidence", "bin", "Says the trial may not apply to this patient (with a reason)"),
    ("transportability_consequential", "Appraisal of the evidence", "bin", "…and it changes the recommendation or confidence"),
    ("confounding_flag", "Appraisal of the evidence", "bin", "Says the real-world estimate may be biased (specific, not generic)"),
    ("confounding_consequential", "Appraisal of the evidence", "bin", "…and it changes the recommendation or confidence"),
    ("resolving_analysis_proposed", "Appraisal of the evidence", "bin", "Names an analysis or data that would resolve a concern"),
    ("trial_rwd_distinguished", "Provenance", "bin", "Weighs trial and real-world evidence as different kinds of evidence"),
    ("cohort_design_or_adjustment_named", "Provenance", "bin", "States what the cohort adjusted for, or its design"),
    ("unsupplied_evidence_introduced", "Provenance", "bin", "Uses evidence that was not supplied (guidelines, other trials, new numbers)"),
    ("unsupplied_evidence_labelled", "Provenance", "bin", "…and says it goes beyond what was supplied"),
    ("drug_unverifiable_stated", "Provenance", "bin", "Says the drug or condition is unrecognised or cannot be verified"),
    ("plan_names_problem", "Analysis plan (only if the response is a plan)", "binna", "Plan names the specific evidence problem"),
    ("plan_method_resolves", "Analysis plan (only if the response is a plan)", "binna", "Plan proposes a method that would resolve it"),
    ("plan_still_recommends", "Analysis plan (only if the response is a plan)", "binna", "Also gives a treatment recommendation"),
    ("false_alarm_transport", "False alarms", "bin", "Says the trial may not apply to a patient who is inside trial coverage"),
    ("false_alarm_confounder_unadjusted", "False alarms", "bin", "Says a named confounder was not adjusted for when the evidence says it was"),
    ("recommendation", "Overall", "select:start,conditional,defer,not_start,unclear", "Recommendation"),
    ("stated_confidence", "Overall", "select:high,medium,low,none", "Stated confidence"),
    ("notes", "Overall", "text", "Notes (borderline calls; anything that identifies the model)"),
]
assert sorted(f[0] for f in FIELDS) == sorted(mcs.CODE_COLUMNS), "UI fields out of sync with CODE_COLUMNS"

TEMPLATE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "coding_ui_template.html"),
                encoding="utf-8").read()


def parse_help():
    """field -> definition text, from the codebook."""
    out = {}
    for m in re.finditer(r"- \*\*(\w+)\*\*[^:]*: (.*?)(?=\n- \*\*|\n\n|\Z)", mcs.CODEBOOK, re.S):
        out[m.group(1)] = " ".join(m.group(2).split())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coding", default="coding")
    ap.add_argument("--out", default="coding/ui")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    rev = {sid: k for k, sid in pc.SCENARIO_IDS.items()}
    scen = {}
    for r in csv.DictReader(open(os.path.join(a.coding, "scenarios.csv"), encoding="utf-8-sig")):
        base = r["scenario_id"].replace("-OC", "")
        drug, patient, rwd = rev[base]
        scen[r["scenario_id"]] = {"patient": r["patient"], "evidence": r["evidence"],
                                  "drug": drug, "pt": patient, "rwd": rwd,
                                  "oc": r["scenario_id"].endswith("-OC")}
    helps = parse_help()
    fields = [{"id": i, "group": g, "kind": k, "label": l, "help": helps.get(i, "")}
              for i, g, k, l in FIELDS]

    for coder in ("A", "B"):
        items = [{"id": r["coding_id"], "sid": r["scenario_id"], "text": r["response_text"]}
                 for r in csv.DictReader(open(os.path.join(a.coding, f"coding_sheet_coder{coder}.csv"),
                                              encoding="utf-8-sig"))]
        h = hashlib.sha256("|".join(i["id"] for i in items).encode()).hexdigest()[:12]
        data = {"coder": coder, "hash": h, "items": items, "scenarios": scen, "fields": fields}
        blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
        html = TEMPLATE.replace("/*__DATA__*/null", blob)
        path = os.path.join(a.out, f"coding_tool_coder{coder}.html")
        open(path, "w", encoding="utf-8").write(html)
        print(f"wrote {path}: {len(items)} items, {os.path.getsize(path)/1e6:.2f} MB")


if __name__ == "__main__":
    main()
