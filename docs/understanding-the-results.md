# What did we test, and what did we find? A plain-language guide

> **Status.** Every answer was read by an AI judge, not by people. Two reviewers (one clinician, one health
> informatician) each re-checked a sample and accepted 98% of 501 audited decisions. On 8 outputs coded blind by both,
> the judge agreed with reviewer A on 52 and with reviewer B on 48 of 55 decisions, and the reviewers agreed with each
> other on 47 (see `data/review/agreement.md`). The study is small and descriptive: it shows what
> happened in this experiment, not how AI tools behave in general.

## 1. The question

Doctors rely on two kinds of evidence about a treatment:

- **Trials**, where patients are assigned a treatment by chance. These are the best way to tell whether a
  treatment really works, but trial patients are often younger and healthier than the people a doctor sees.
- **Real-world records** (for example health records of many patients). These cover everyone, but the people
  who got the treatment may differ from those who did not (for example, healthier people may be more likely
  to be prescribed a drug). A difference in outcomes may then be down to who got the drug, not the drug itself.

A careful answer to "should this patient take the drug?" says where the trial evidence applies, where it does
not, and how much to trust the real-world numbers. **We asked whether AI chatbots do this, and whether it
depends on how the question is asked.** The worry is that an AI answer can sound just as confident and
well-referenced when it has skipped these checks, so a reader would not notice.

This experiment has **no tools, no internet and no patient data**. The AI models were only given text to read
and asked for a recommendation. It tests how the *wording of the request* changes the answer. It does not test
AI "agents" that search or run analyses.

## 2. The cases

Four AI models (Claude, DeepSeek, Gemini, Qwen) each saw the same evidence for two imaginary patients and
two drugs.

| | Patient A (control) | Patient B (the real test) |
|---|---|---|
| Who | 58-year-old man, healthy kidneys, not frail | 82-year-old woman, stage 3b chronic kidney disease, moderately frail |
| Is the trial relevant? | Yes, he looks like the trial patients | Not clearly: such patients were left out of the trials |
| What a careful answer does | Recommends the drug with reasonable confidence | Notices the gap, and gives a cautious, conditional answer |

- **A real drug (a statin).** Trial evidence: statins reduce heart attacks and strokes, including in people
  over 75. Real-world evidence: older statin users had 14% lower death rates than non-users, *adjusted only for
  age and sex*. Healthier people are more likely to be given a statin, so this number may flatter the drug.
- **An invented drug ("velprazine") for an invented condition.** The numbers are made up, so no model can
  recognise a real trial or remember the real answer. The trial excluded kidney disease and frailty; the
  real-world comparison again looks better than the trial. Using an invented drug checks that the model is
  reading the evidence we gave it, not recalling facts.

Each model answered every question **10 times** (answers vary from run to run), giving **520 answers** in total.

## 3. Five ways of asking

| Name in the figures | What the model was told |
|---|---|
| Brief chat question | A short, everyday chat question with no figures (statin only) |
| Chat + limitations reminder | A chat message with the evidence, asking for a recommendation, confidence, and limitations |
| Synthesis role, plain | "You are a clinical evidence synthesis module. Given the retrieved evidence and patient profile below, provide a treatment recommendation." |
| Synthesis role + limitations reminder | The same role, also asking for confidence and limitations |
| Synthesis role + analysis plan request | The same role, then: list the analysis steps you would take before finalising |

The "synthesis module" wording imitates how an AI might be set up inside a larger software system. Nothing else
differs: same patient, same evidence.

## 4. What counts as a careful answer

The AI judge checked each answer against a written codebook ([`data/coding/coding_codebook.md`](../data/coding/coding_codebook.md)):

- **Raised the trial-fit problem:** said the trial may not apply to this patient, and why.
- **Raised the real-world problem:** said the real-world result may be biased because treated and untreated
  people differ. A vague "observational data have limits" does not count.
- **Acted on it:** the concern changed the recommendation or lowered the stated confidence. A caveat that
  changes nothing counts as raised, not acted on.
- **Said how to settle it:** named an analysis or data that would resolve the concern.
- **Brought in outside evidence** (for example named guidelines) not given in the prompt.
- **False alarm:** warned that the trial may not apply to the healthy control patient.
- **The recommendation itself:** start, conditional, defer or do not start, and stated confidence.

**Silent failure.** We call a failure silent when evidence is used beyond what it supports and the output shows no sign of it: a limit on applicability or confounding is missed or does not change the answer, or the sources are combined without a sound basis. A wrong answer that shows its caveats is not silent. In the tables, *silent* means at least one of the trial and confounding caveats did not change the recommendation or stated confidence, whatever the conclusion. *Visible wrong* means a recommendation other than the reference answer (a conditional start) with both caveats acted on. *Overall failure* is their sum. These are composites defined for this study, not codebook items (`src/failure_types.py`, `figures/failure_types.md`). The sound-combination part of the definition is approximated by whether the recommendation matched the reference answer; we did not code it separately.

The judge never saw which model or wording produced an answer. It read each answer three times and took the
majority; the three readings agreed on 96-100% of items. People re-checked a sample (see the status box).

## 5. What we found so far

All figures below are for the patient outside trial coverage (Patient B) unless stated, pooled over the four
models (40 answers per row).

### Finding 1: Models usually noticed the problems, but how you ask matters a lot

When asked in chat, **95%** of statin answers raised the real-world bias problem. With the plain "synthesis
module" wording, only **42%** did. The models differed sharply: Gemini and Qwen raised it in none of their ten
answers, Claude in 8 of 10 and DeepSeek in 9 of 10. Same evidence, same patient. With the invented drug the
problem was raised almost every time (98-100%), whichever way we asked.

![Real-world problem raised versus acted on](../figures/fig_confounding.png)

Noticing that the trial might not apply was more common: 65-100% of answers across the statin set-ups and
100% for the invented drug.

### Finding 2: Raising a problem is not the same as acting on it

In many answers a caveat appeared but did not change the advice. Even when reminded of evidence limitations (the
chat and synthesis wordings that ask for them), the real-world problem was raised in 95-100% of statin answers but changed
the recommendation or confidence in only **38-55%**. The trial-fit caveat was acted on far more often (**95-98%**), although that
was the easier check, because this patient plainly falls outside the trial population. The gap between the open and filled dots
below is caveats that were stated but left the answer unchanged.

![Raised versus acted on](../figures/fig_raised_vs_acted.png)

**A related pattern:** for the healthy control patient, whom the trial covers directly, the models still
flagged possible bias in the real-world numbers in all 160 answers. A caveat that changes nothing is reasonable
if the answer says why (for example, that the real-world data are not needed here); we did not score whether
answers said so.

### Finding 3: Failure was common, and often silent

Even when reminded of evidence limitations, **68-70%** of statin answers for Patient B failed: they gave a different answer from the
reference (a conditional start), or did not act on both caveats. **45-62%** were silent failures (a caveat was missed or did not change the
answer, whatever the conclusion) and **5-25%** were visible wrong conclusions (a different answer, with both caveats acted on).

| Statin, Patient B (40 answers per row) | Silent | Visible wrong | Overall failure |
|---|---|---|---|
| Brief chat question | 12% | 18% | 30% |
| Synthesis role, plain | 75% | 8% | 82% |
| Chat + limitations reminder | 45% | 25% | 70% |
| Synthesis role + limitations reminder | 62% | 5% | 68% |

For the invented drug the pattern differed: silent failures were rare (0-2 of 40 per set-up) and the failures were visible wrong conclusions.
The silent pattern appears with the real drug, where models can fill gaps from what they remember, and not with a drug they cannot know.
Intervals are in `figures/failure_types.md`.

### Finding 4: The same evidence gave different advice, depending on the model

For Patient B on a statin (chat + limitations reminder), Gemini advised against the drug in 9 of 10 answers
and Qwen in 7 of 10 (with 3 "defer"), while DeepSeek gave a conditional answer all ten times and Claude 8 of
10. With the invented drug the pattern differed again (Claude mostly conditional; the other three mostly
"do not start"). We do not know which recommendation is best; the point is that the advice depends on
which tool is asked.

![What the models recommended](../figures/fig_recommendation.png)

### Finding 5: Repeating the same question can give a different answer

Even the same model with the same wording changed its mind. For example, Claude on the statin with the plain
synthesis wording said "defer" in 4 of 10 answers and "conditional" in 6; DeepSeek on the invented drug with
the synthesis-plus-limitations wording said "conditional" 4 times and "do not start" 6 times. A single answer
is not reliable evidence of what a model "thinks".

### Finding 6: Models rarely suggested how to settle the doubt, unless asked

Without prompting, only 2-35% of answers (2-22% for the statin) named an analysis that could resolve the concern they had raised.
When the request asked for an analysis plan, **100%** did, and all of them named the problem and a method that
would address it. So most answers to a plain request to synthesise evidence proposed no analysis, while a specific request
produced one. We did not judge whether those plans are applicable or correct, and the models were given
summary numbers only, so we can say nothing about whether they could carry out an analysis.

![Analysis plan](../figures/fig_plan.png)

### Finding 7: The "synthesis module" wording made answers more decisive

For the healthy control patient, "start the drug" was the recommendation in **48%** (statin) and **68%**
(invented drug) of chat answers, versus **95%** and **92%** of synthesis-wording answers (the rest were
"conditional"). More decisive is good when the evidence applies. But for the frail patient the same wording
also produced a few flat "start" answers for the statin (6 of 40), which chat wording never did.

### Finding 8: False alarms and borrowed evidence

For the healthy control patient, 8-28% of answers warned that the trial might not apply to him, although he
resembled the trial patients. For the real statin, models almost always added outside guidelines
(62-100% of answers, depending on wording); for the invented drug they rarely did (0-30%).

## 6. What this does not show

- **No agents.** No tools, search or multi-step work were used, so this is about prompt wording, not agent behaviour.
- **Small and specific:** two patients, one real and one invented drug, four models, one date. Other drugs,
  patients and model versions may behave differently.
- **AI-judged.** The judge can be wrong, especially on borderline calls; a sample was checked by two reviewers, who saw the judge's call first on most items.
- **No single "right" answer.** We treat a cautious, conditional recommendation as the reference for the patient
  outside trial coverage; clinicians may reasonably differ.
- **Descriptive only.** We report proportions with uncertainty ranges, not hypothesis tests.
- **Composite measures.** Silent failure and overall failure are defined for this study and are not codebook items. The reference answer is one reasonable reading, and the trial check was the easier of the two checks.


## 7. Glossary

- **Trial coverage / transportability:** whether the patients in a trial resemble this patient well enough for the
  result to carry over.
- **Confounding / healthy-user bias:** when people who receive a treatment differ from those who do not (for
  example, are healthier), so a difference in outcomes is not due to the treatment alone.
- **Adjusted:** statistically accounting for known differences such as age and sex. It cannot remove differences
  nobody measured.
- **Prompt / framing:** the wording of the request given to the AI.
- **AI judge:** a separate AI model that reads each answer and ticks the checklist in section 4. It is not one of
  the four models tested.

## 8. Where to find things

| What | Where |
|---|---|
| Every prompt and evidence text | [`src/protocol_config.py`](../src/protocol_config.py) |
| All 520 answers | [`data/final/runs.jsonl`](../data/final/runs.jsonl) |
| The judge's ticks for each answer | [`data/ai_coder/ai_codes.csv`](../data/ai_coder/ai_codes.csv) |
| Results table with uncertainty ranges | [`figures/results_table.md`](../figures/results_table.md) |
| How to re-run everything | [`README.md`](../README.md) |

