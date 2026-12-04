# Do LLMs carry evidential caveats into recommendations? A controlled illustration

Code and data for a small controlled illustration of how prompt framing changes whether LLMs carry
evidential caveats into treatment recommendations when combining trial and real-world evidence.

Four reasoning LLMs (Claude Sonnet 5, DeepSeek, Gemini 3.6 Flash, Qwen 3.7-Plus) received the same
trial estimate and real-world cohort estimate for a patient inside trial coverage (P1) and one outside
it (P3), for a real drug (statin) and a synthetic drug (velprazine, to limit recall of known trials).
Five prompt framings were used (conversational, synthesis-module role with and without a length/content
specification, synthesis plus an analysis-plan request, and a brief chat question), ten
repeats per cell. **No tools, retrieval or web search were used: the study tests prompt framing, not agents.**
Outputs were coded by an AI judge against a codebook and a sample was checked by clinician reviewers.
Figures are descriptive. The synthetic patients and drug contain no real patient data.

Repository: https://github.com/knowlab/rct-rwd-llm-illustration

**To check the results in plain English, read the [guide to the cases and results](https://github.com/knowlab/rct-rwd-llm-illustration/blob/main/docs/understanding-the-results.md).**

## Layout
| Path | Content |
|---|---|
| `src/protocol_config.py` | Frozen prompts, evidence blocks, patients, cells and arms (protocol version inside) |
| `src/run_cases.py` | Runs all jobs in randomised order and logs every call (resumable) |
| `src/merge_runs.py`, `src/sense_check.py` | Build the final run set; integrity and blinding checks |
| `src/make_coding_sheets.py`, `build_coding_ui.py`, `make_human_sheets.py` | Blinded coding sheets and pages |
| `src/ai_judge.py`, `validate_ai.py`, `build_review.py`, `validate_review.py` | AI coder; agreement with humans; human review |
| `src/make_results.py`, `make_results2.py`, `analyze.py` | Figures and tables; Wilson intervals |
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
```
`data/coding/coding_key.csv` (maps coding IDs to model and arm) is written by `make_coding_sheets.py`
(not committed, see Notes); [TODO: confirm it is reproducible from the seed before release]. Model outputs vary between API calls; re-running will not reproduce the
logged text. The logged runs are the data.

## Notes
- Model IDs returned by each API are in `runs.jsonl`. Reasoning settings are in `config/models_openrouter.json`.
- Human review data (`review/`) and the key are withheld until the review is finished.
- Human-coded development and validation sets are not included here. [TODO]
- Licence: [TODO: e.g. MIT for code, CC-BY-4.0 for data]. Citation: [TODO].
