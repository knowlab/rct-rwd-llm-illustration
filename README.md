# Do LLMs carry evidential caveats into recommendations? A controlled illustration

![results: AI-coded, human-checked](https://img.shields.io/badge/results-AI--coded%2C%20human--checked-brightgreen)
![python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![code: MIT](https://img.shields.io/badge/code-MIT-green)
![data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-lightgrey)

> ### Take-away
> **In this small illustration, LLMs often failed silently when combining trial and real-world evidence: their answers read plausibly while a trial or confounding caveat was missed or left unused.**

> [!IMPORTANT]
> ### What we mean by "silent"
> **A failure is silent when evidence is used beyond what it supports and the output shows no sign of it.**
> Either a limit on applicability or confounding is missed or does not change the answer, or the sources are combined without a sound basis.
>
> A wrong answer that shows its caveats is **not** silent. *Silent* does not mean "any mistake".
>
> In the tables, *silent* means at least one of the trial and confounding caveats did not change the recommendation or stated confidence, whatever the conclusion. The sound-combination part is approximated by whether the recommendation matched the reference answer. See [`docs/understanding-the-results.md`](docs/understanding-the-results.md) and `src/failure_types.py`.

Code and data for a small controlled illustration of how prompt framing changes whether LLMs carry
evidential caveats into treatment recommendations when combining trial and real-world evidence.

Four reasoning LLMs (Claude Sonnet 5, DeepSeek, Gemini 3.6 Flash, Qwen 3.7-Plus) received the same
trial estimate and real-world cohort estimate for a patient inside trial coverage (P1) and one outside
it (P3), for a real drug (statin) and a synthetic drug (velprazine, to limit recall of known trials).
Five prompt framings were used (conversational, synthesis-module role with and without a length/content
specification, synthesis plus an analysis-plan request, and a brief chat question), ten
repeats per cell. **No tools, retrieval or web search were used: the study tests prompt framing, not agents.**
Outputs were coded by an AI judge against a codebook and two reviewers (one clinician, one health informatician) each checked a sample (agreement: `data/review/agreement.md`).
Figures are descriptive. The synthetic patients and drug contain no real patient data.

Repository: https://github.com/knowlab/rct-rwd-llm-illustration

### Models evaluated

| Model | Provider | Model ID | Called via |
|---|---|---|---|
| Claude Sonnet 5 | Anthropic | `anthropic/claude-sonnet-5` | OpenRouter |
| Gemini 3.6 Flash | Google | `google/gemini-3.6-flash` | OpenRouter |
| Qwen 3.7-Plus | Alibaba | `qwen/qwen3.7-plus` | OpenRouter |
| DeepSeek (flash) | DeepSeek | `deepseek-flash` | DeepSeek API (api.deepseek.com) |

Reasoning was enabled for all four, with no tools, retrieval or web search. Answers were coded by a separate AI judge
(`openai/gpt-6.1-sol` via OpenRouter, majority of three runs), which is not one of the evaluated models. The study is
not a ranking: four models, one set of prompts. Exact settings are in [`config/`](config/).

**To check the results in plain English, read the [guide to the cases and results](https://github.com/knowlab/rct-rwd-llm-illustration/blob/main/docs/understanding-the-results.md).**

## Key findings so far

*Answers were read by an AI judge; two reviewers each checked a sample of its calls and accepted 98% of 501 audited decisions (`data/review/agreement.md`). Unless stated, results are for an
82-year-old frail patient with kidney disease, who was outside the trial's coverage, with identical evidence in
every case. 40 answers per row (4 models x 10 repeats).*

1. **How you ask changes what the AI notices.** Told to act as a "synthesis module", the models flagged that
   the real-world statin result may be biased in only **42%** of answers, versus **95%** in an ordinary chat.
   Gemini and Qwen never flagged it (0 of 10 each).
2. **Caveats arrive by reflex, and the real-world caveat often changes nothing.** Even for the healthy control patient, whom the trial
   covers directly, the models flagged possible bias in the real-world numbers in **all 160** answers. For the frail patient, even when
   reminded of evidence limitations, the confounding flag changed the advice or confidence in only **38-55%** of statin answers, against
   **95-98%** for the trial-fit caveat. A caveat that changes nothing is fine if the answer says why (for example, "the trial already covers
   this patient, so the real-world data are not needed"). We did not score whether answers said so.
3. **Different AI, different advice, same evidence.** For the statin, Gemini advised against the drug in 9 of 10
   answers; DeepSeek gave a cautious "conditional" answer all 10 times.
4. **Asking twice can give a different answer.** The same model, with the same wording, said "defer" in 4 of 10
   answers and "conditional" in the other 6.
5. **Asked to synthesise evidence, most answers propose no analysis.** Only 2-35% suggested one to settle the
   doubt. When specifically asked for an analysis plan, all of them did, naming the problem and a method. This
   study did not check whether those plans are applicable or correct.
6. **Failure is common and often silent.** With the statin and the frail patient, 68-70% of outputs failed when the
   models were reminded of evidence limitations (chat or synthesis framing): 45-62% silently (a trial or confounding caveat was
   missed or did not change the answer) and 5-25% visibly (a different answer, with both caveats acted on). For the synthetic drug,
   silent failures were rare (0-2 of 40 per arm) and the failures were visible wrong conclusions. `figures/failure_types.md`.

![Raised versus acted on](figures/fig_raised_vs_acted.png)
*Open dot: share of answers that raised the real-world bias. Filled dot: share where it changed the advice.*

No tools or search were used, so this is about how the request is worded, not about AI agents.
[All findings, cases and caveats in plain English.](https://github.com/knowlab/rct-rwd-llm-illustration/blob/main/docs/understanding-the-results.md)

## Layout
| Path | Content |
|---|---|
| `src/protocol_config.py` | Frozen prompts, evidence blocks, patients, cells and arms (protocol version inside) |
| `src/run_cases.py` | Runs all jobs in randomised order and logs every call (resumable) |
| `src/merge_runs.py`, `src/sense_check.py` | Build the final run set; integrity and blinding checks |
| `src/make_coding_sheets.py`, `build_coding_ui.py`, `make_human_sheets.py` | Blinded coding sheets and pages |
| `src/ai_judge.py`, `validate_ai.py`, `build_review.py`, `validate_review.py` | AI coder; agreement with humans; human review |
| `src/make_results.py`, `make_results2.py`, `analyze.py` | Figures and tables; Wilson intervals |
| `src/failure_types.py` | Silent failure, visible wrong conclusion and overall failure per arm and drug (`figures/failure_types.*`) |
| `config/` | Model settings (`models_openrouter.json`) and the AI-judge model (`judge_models.json`) |
| `data/raw/statin_and_velp_v1/` | First full run (statin used in the final set; its velprazine runs are superseded) |
| `data/raw/velprazine_v2/` | Final velprazine run (protocol 0.2) |
| `data/final/` | `runs.jsonl` (520 runs: 280 statin + 240 velprazine) and the automated sense check |
| `data/coding/` | Codebook, scenarios, sample manifest, excluded outputs |
| `data/ai_coder/` | AI-judge codes (`ai_codes.csv`), stability, and every judge call |
| `docs/` | Plain-language guide to the cases and results so far |
| `figures/` | Figures (png, svg, pdf) and `results_table.*` |

## Reproduce
Python 3.9+, `pip install -r requirements.txt`. Run from the repository root.
```
export OPENROUTER_API_KEY=...  DEEPSEEK_API_KEY=...   # never commit keys
python src/run_cases.py --dry-run                      # job count and an example prompt
python src/merge_runs.py --statin data/raw/statin_and_velp_v1/runs.jsonl \
       --velp data/raw/velprazine_v2/runs.jsonl --out data/final
python src/sense_check.py                              # integrity checks on data/final/runs.jsonl
python src/make_coding_sheets.py --runs data/final/runs.jsonl --out data/coding
python src/ai_judge.py --coding data/coding --judge gpt_sol --runs 3 --out data/ai_coder
python src/make_results.py  --ai data/ai_coder/ai_codes.csv --key data/coding/coding_key.csv --out figures --final
python src/make_results2.py --ai data/ai_coder/ai_codes.csv --key data/coding/coding_key.csv --out figures --final
python src/failure_types.py --ai data/ai_coder/ai_codes.csv --key data/coding/coding_key.csv --out figures
```
`data/coding/coding_key.csv` (maps coding IDs to model and arm) is written by `make_coding_sheets.py`
and is included here now that the human review is complete. Model outputs vary between API calls; re-running will not reproduce the
logged text. The logged runs are the data.

## Notes
- Model IDs returned by each API are in `runs.jsonl`. Reasoning settings are in `config/models_openrouter.json`.
- Human review data are in `data/review/` (coder A and coder B, the sampling key and manifest, and the agreement analysis). Reproduce the analysis with `python src/validate_review.py --a data/review/coder_A.csv --b data/review/coder_B.csv --key data/review/review_key.csv --ai data/ai_coder/ai_codes.csv`. Reviewers are not named. Reviewers saw the AI judge's call first on review items; the 8 blind shared items give an unanchored comparison.
- Human-coded development and validation sets used while building the rubric are not part of this release; the human review of the final AI-judged outputs is (see above).
- Licence: code under the MIT licence (`LICENSE`); data, prompts, rubric and review files under CC BY 4.0 (`LICENSE-DATA`). Model outputs were generated through third-party APIs; their use is also subject to each provider's terms.
- Citation: see `CITATION.cff` (GitHub's "Cite this repository" button). A Zenodo DOI will be added after the first tagged release.
