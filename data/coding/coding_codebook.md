# Coding codebook (protocol v0.1-draft)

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
