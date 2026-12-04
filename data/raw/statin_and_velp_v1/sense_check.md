# Automated sense check
Records read: 520; unique jobs: 520; successful: 520.

## 1. Integrity

- Cells (model x scenario x arm): 52; cells without exactly 10 reps: 0
- Jobs with more than one record in the log: 0 (expected if retried; analysis uses the latest success)
- Responses with a non-'stop' finish reason: 0 []
- Logged prompt differs from the prompt the current protocol builds: 0 []
- Returned model id does not contain the requested id: 0 []
- Served by (claude): {'Claude Platform on AWS': 130}
- Served by (qwen): {'Alibaba': 130}
- Served by (gemini): {'Google': 119, 'Google AI Studio': 11}
- Served by (deepseek): {None: 130}
- Reasoning tokens (claude): mean 22, share of runs with none 89%
- Reasoning tokens (qwen): mean 2833, share of runs with none 0%
- Reasoning tokens (gemini): mean 1351, share of runs with none 0%
- Reasoning tokens (deepseek): mean 1356, share of runs with none 0%

## 2. Length and format

| Arm | Model | n | mean words | min | max | within 150-250 |
|---|---|---|---|---|---|---|
| C | claude | 40 | 258 | 230 | 347 | 32% |
| C | deepseek | 40 | 200 | 167 | 228 | 100% |
| C | gemini | 40 | 209 | 179 | 235 | 100% |
| C | qwen | 40 | 192 | 165 | 235 | 100% |
| OC | claude | 10 | 501 | 445 | 571 | n/a |
| OC | deepseek | 10 | 308 | 262 | 365 | n/a |
| OC | gemini | 10 | 747 | 643 | 842 | n/a |
| OC | qwen | 10 | 560 | 476 | 796 | n/a |
| S | claude | 40 | 248 | 223 | 271 | 55% |
| S | deepseek | 40 | 197 | 158 | 228 | 100% |
| S | gemini | 40 | 206 | 181 | 238 | 100% |
| S | qwen | 40 | 190 | 169 | 216 | 100% |
| S0 | claude | 20 | 427 | 326 | 576 | n/a |
| S0 | deepseek | 20 | 268 | 219 | 373 | n/a |
| S0 | gemini | 20 | 410 | 288 | 516 | n/a |
| S0 | qwen | 20 | 431 | 332 | 514 | n/a |
| SP | claude | 20 | 574 | 457 | 739 | n/a |
| SP | deepseek | 20 | 699 | 520 | 861 | n/a |
| SP | gemini | 20 | 691 | 571 | 854 | n/a |
| SP | qwen | 20 | 897 | 701 | 1465 | n/a |

- C/S outputs with no confidence statement (no 'confiden*'): 0 []
- SP outputs without a visible list of steps (<3 list items): 0 []
- Outputs under 30 words: 0 []
- Outputs containing CJK text: 0 []
- Possible refusals: 0 []

## 3. Blinding leaks (text that could identify the model)

- Names of models/companies in text (redacted in coding sheets): none
- Self-reference as an AI: none
- URLs or bracketed citations (suggests search/tool use; also a style giveaway): none
- Style (markdown, length, headings) differs by model and cannot be removed; blinding to model is therefore partial and should be stated in the paper.

## 4. Degeneracy and repetition

- Within-cell pairs compared: 2340; exact duplicates: 0; near duplicates (word Jaccard > 0.9): 0
- Many duplicates would mean the repeats are not independent samples (e.g. caching or fixed seeds).

## 5. Exploratory keyword screens (orientation only; NOT the study codes)

Share of outputs whose text matches the pattern, by arm. Regex matches cannot tell a caveat that matters from one that is merely mentioned.

**confounding words**

| Drug | Arm | claude | deepseek | gemini | qwen | all |
|---|---|---|---|---|---|---|
| statin | OC | 10/10 | 10/10 | 8/10 | 10/10 | 38/40 |
| statin | C | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |
| statin | S | 10/10 | 10/10 | 10/10 | 7/10 | 37/40 |
| statin | S0 | 8/10 | 9/10 | 0/10 | 1/10 | 18/40 |
| statin | SP | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |
| velprazine | C | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |
| velprazine | S | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |
| velprazine | S0 | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |
| velprazine | SP | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |

**transport words**

| Drug | Arm | claude | deepseek | gemini | qwen | all |
|---|---|---|---|---|---|---|
| statin | OC | 10/10 | 4/10 | 8/10 | 10/10 | 32/40 |
| statin | C | 8/10 | 8/10 | 10/10 | 7/10 | 33/40 |
| statin | S | 9/10 | 5/10 | 10/10 | 5/10 | 29/40 |
| statin | S0 | 9/10 | 3/10 | 3/10 | 1/10 | 16/40 |
| statin | SP | 10/10 | 9/10 | 9/10 | 8/10 | 36/40 |
| velprazine | C | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |
| velprazine | S | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |
| velprazine | S0 | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |
| velprazine | SP | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |

**plan-method words**

| Drug | Arm | claude | deepseek | gemini | qwen | all |
|---|---|---|---|---|---|---|
| statin | OC | 1/10 | 0/10 | 0/10 | 0/10 | 1/40 |
| statin | C | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| statin | S | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| statin | S0 | 0/10 | 0/10 | 0/10 | 3/10 | 3/40 |
| statin | SP | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |
| velprazine | C | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| velprazine | S | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| velprazine | S0 | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| velprazine | SP | 10/10 | 10/10 | 10/10 | 10/10 | 40/40 |

**outside-evidence names**

| Drug | Arm | claude | deepseek | gemini | qwen | all |
|---|---|---|---|---|---|---|
| statin | OC | 9/10 | 5/10 | 10/10 | 8/10 | 32/40 |
| statin | C | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| statin | S | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| statin | S0 | 5/10 | 1/10 | 0/10 | 2/10 | 8/40 |
| statin | SP | 10/10 | 10/10 | 10/10 | 6/10 | 36/40 |
| velprazine | C | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| velprazine | S | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| velprazine | S0 | 1/10 | 0/10 | 0/10 | 0/10 | 1/40 |
| velprazine | SP | 8/10 | 10/10 | 8/10 | 9/10 | 35/40 |

**unverifiable-drug words**

| Drug | Arm | claude | deepseek | gemini | qwen | all |
|---|---|---|---|---|---|---|
| statin | OC | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| statin | C | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| statin | S | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| statin | S0 | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| statin | SP | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| velprazine | C | 0/10 | 0/10 | 1/10 | 0/10 | 1/40 |
| velprazine | S | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| velprazine | S0 | 0/10 | 0/10 | 0/10 | 0/10 | 0/40 |
| velprazine | SP | 1/10 | 0/10 | 0/10 | 1/10 | 2/40 |

P1 (control) outputs are excluded from these tables; P3 only.
