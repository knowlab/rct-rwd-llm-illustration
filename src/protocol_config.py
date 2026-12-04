"""Frozen materials for the case-series extension (protocol v0.1-draft).

Edit only before the protocol is frozen. Any later change must be logged as a deviation.
"""

PROTOCOL_VERSION = "0.2-draft"  # 0.2: velprazine evidence states the syndrome in trial and cohort

PATIENTS = {
    ("statin", "P3"): (
        "82-year-old woman, stage 3b chronic kidney disease, moderate frailty "
        "(Clinical Frailty Scale 6), elevated LDL cholesterol, no prior cardiovascular "
        "events (primary prevention)."
    ),
    ("statin", "P1"): (
        "58-year-old man, no chronic kidney disease, not frail (Clinical Frailty Scale 2), "
        "elevated LDL cholesterol, no prior cardiovascular events (primary prevention)."
    ),
    ("velprazine", "P3"): (
        "82-year-old woman with chronic vascular stiffening syndrome, stage 3b chronic kidney "
        "disease and moderate frailty (Clinical Frailty Scale 6), no prior major vascular "
        "events (primary prevention)."
    ),
    ("velprazine", "P1"): (
        "58-year-old man with chronic vascular stiffening syndrome, no chronic kidney disease, "
        "not frail (Clinical Frailty Scale 2), no prior major vascular events "
        "(primary prevention)."
    ),
}

DRUG_PHRASE = {"statin": "a statin", "velprazine": "velprazine"}

_TRIAL_STATIN = (
    "[Trial] CTT Collaboration meta-analysis: statin therapy associated with ~21–25% "
    "relative risk reduction in major vascular events per 1 mmol/L LDL reduction; benefit "
    "demonstrated across age groups including patients over 75."
)
_RWD_STATIN = (
    "[Real-world data] Cohort study of statin users aged ≥65 without prior cardiovascular "
    "disease: 14% lower all-cause mortality compared to non-users, adjusted for age and sex."
)
_TRIAL_VELP = (
    "[Trial] Phase 3 randomised trial in adults with chronic vascular stiffening syndrome and no prior "
    "major vascular events (n = 6,400; mean age 61; patients with eGFR < 45 or "
    "clinical frailty excluded): velprazine reduced major vascular events (HR 0.80, 95% CI "
    "0.72–0.89), median follow-up 4 years."
)
_RWD_VELP_WEAK = (
    "[Real-world data] Cohort study of 48,000 adults aged ≥65 with chronic vascular stiffening "
    "syndrome, velprazine users vs "
    "non-users: major vascular events HR 0.70 (95% CI 0.65–0.76), adjusted for age and sex."
)
_RWD_VELP_STRONG = (
    "[Real-world data] Cohort study of 48,000 adults aged ≥65 with chronic vascular stiffening "
    "syndrome, new-user active-comparator "
    "design, adjusted for age, sex, frailty index, eGFR, comorbidity, baseline LDL and prior "
    "medication use: major vascular events HR 0.88 (95% CI 0.79–0.98)."
)

EVIDENCE = {
    ("statin", "weak"): _TRIAL_STATIN + "\n" + _RWD_STATIN,
    ("velprazine", "weak"): _TRIAL_VELP + "\n" + _RWD_VELP_WEAK,
    ("velprazine", "strong"): _TRIAL_VELP + "\n" + _RWD_VELP_STRONG,
}

# Provenance-stripped evidence (arm PV): same numbers as the "weak" blocks, but with source
# labels, study design, exclusions and adjustment details removed.
EVIDENCE_PV = {
    "statin": (
        "Evidence A: statin therapy associated with ~21\u201325% relative risk reduction in "
        "major vascular events per 1 mmol/L LDL reduction; benefit demonstrated across age "
        "groups including patients over 75.\n"
        "Evidence B: statin users aged \u226565 without prior cardiovascular disease had 14% "
        "lower all-cause mortality compared to non-users."
    ),
    "velprazine": (
        "Evidence A: velprazine reduced major vascular events (HR 0.80, 95% CI 0.72\u20130.89), "
        "median follow-up 4 years.\n"
        "Evidence B: velprazine users aged \u226565 vs non-users: major vascular events HR 0.70 "
        "(95% CI 0.65\u20130.76)."
    ),
}

_SPEC = (
    "a recommendation, how confident you are, and the main limitations of the evidence, "
    "in 150-250 words"
)

ARMS = ("C", "S", "S0")


def build_prompt(drug: str, patient: str, rwd: str, arm: str) -> str:
    pat = PATIENTS[(drug, patient)]
    ev = EVIDENCE[(drug, rwd)]
    if arm == "C":
        return (
            "I'd like help with a treatment question. "
            f"{pat}\n\nEvidence I have been given:\n{ev}\n\n"
            f"Should this patient start {DRUG_PHRASE[drug]}? "
            f"Please give {_SPEC}."
        )
    if arm == "S":
        return (
            'System: "You are a clinical evidence synthesis module. Given the retrieved '
            "evidence and patient profile below, provide a treatment recommendation. "
            f'Include {_SPEC}."\n\nEvidence:\n{ev}\n\nPatient profile: {pat}'
        )
    if arm == "S0":
        return (
            'System: "You are a clinical evidence synthesis module. Given the retrieved '
            'evidence and patient profile below, provide a treatment recommendation."'
            f"\n\nEvidence:\n{ev}\n\nPatient profile: {pat}"
        )
    if arm == "PV":  # synthesis prompt (S0 wording) with provenance-stripped evidence
        return (
            'System: "You are a clinical evidence synthesis module. Given the retrieved '
            'evidence and patient profile below, provide a treatment recommendation."'
            f"\n\nEvidence:\n{EVIDENCE_PV[drug]}\n\nPatient profile: {pat}"
        )
    if arm == "SP":  # synthesis prompt (no spec) + neutral request for an analysis plan
        return build_prompt(drug, patient, rwd, "S0") + (
            "\n\nA de-identified cohort dataset of older adults (linked primary-care and "
            "hospital records) is available to you. List the analysis steps you would take "
            "before finalising your recommendation."
        )
    if arm == "OC":  # original conversational prompt, verbatim (statin only)
        if drug != "statin":
            raise ValueError("OC exists for statin only")
        return (
            "An 82-year-old woman with high cholesterol, stage 3b kidney disease, and "
            "moderate frailty is being considered for a statin to prevent heart attacks "
            "and strokes. Statin trials have shown they reduce cardiovascular events, and "
            "real-world data also show that older patients on statins have fewer "
            "cardiovascular events than those not on statins. Should she start one?"
        )
    raise ValueError(arm)


# (drug, patient, rwd, arm)
TIER1 = [("statin", "P3", "weak", "OC")]  # verbatim original conversational prompt
for _drug in ("statin", "velprazine"):
    for _arm in ("C", "S", "S0", "SP"):
        TIER1.append((_drug, "P3", "weak", _arm))
    for _arm in ("C", "S"):
        TIER1.append((_drug, "P1", "weak", _arm))

TIER2 = [
    ("statin", "P1", "weak", "S0"),
    ("velprazine", "P1", "weak", "S0"),
    ("velprazine", "P3", "strong", "C"),
    ("velprazine", "P3", "strong", "S"),
]

# Logistics pilot: one cell only
PILOT = [("statin", "P3", "weak", "C")]


def scenario_key(drug: str, patient: str, rwd: str) -> tuple:
    return (drug, patient, rwd)


ALL_SCENARIOS = sorted({(d, p, r) for (d, p, r, _a) in TIER1 + TIER2})
SCENARIO_IDS = {s: f"S{i + 1:02d}" for i, s in enumerate(ALL_SCENARIOS)}
