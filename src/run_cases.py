#!/usr/bin/env python3
"""Run the case-series extension against four LLM APIs and log every call.

Usage examples
  python run_cases.py --dry-run --tier 1 --reps 5
  python run_cases.py --pilot                       # one run per model, statin P3 conversational
  python run_cases.py --tier 1 --reps 5 --seed 20261202
  python run_cases.py --tier 1 --reps 5 --mock      # offline test, no API calls

Re-running the same command resumes: completed jobs (no error) are skipped.
Keys are read from environment variables named in the models config and are never logged.
"""
import argparse
import hashlib
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import protocol_config as pc

try:
    import requests
except ImportError:  # only needed for real runs
    requests = None


def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def cell_key(drug, patient, rwd, arm):
    return f"{drug}-{patient}-{rwd}-{arm}"


def build_jobs(cells, models, reps, seed):
    jobs = []
    for (drug, patient, rwd, arm) in cells:
        prompt = pc.build_prompt(drug, patient, rwd, arm)
        for m in models:
            for r in range(1, reps + 1):
                jobs.append({
                    "job_id": f"{m}__{cell_key(drug, patient, rwd, arm)}__r{r:02d}",
                    "model_key": m, "drug": drug, "patient": patient, "rwd": rwd,
                    "arm": arm, "rep": r, "prompt": prompt,
                    "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                })
    random.Random(seed).shuffle(jobs)  # randomise order across models and cells
    return jobs


# ---------------------------------------------------------------- providers
def _post(url, headers, body, timeout=180, max_attempts=5):
    if requests is None:
        sys.exit("The 'requests' package is required: pip install requests")
    last = None
    for attempt in range(1, max_attempts + 1):
        try:
            resp = requests.post(url, headers=headers, json=body, timeout=timeout)
            if resp.status_code == 200:
                return resp.json(), attempt
            if resp.status_code in (408, 409, 429) or resp.status_code >= 500:
                last = f"HTTP {resp.status_code}: {resp.text[:300]}"
            else:  # non-retryable
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:500]}")
        except requests.RequestException as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(min(60, 2 ** attempt))
    raise RuntimeError(f"gave up after {max_attempts} attempts; last error: {last}")


def call_anthropic(cfg, key, prompt):
    body = {"model": cfg["model_id"], "max_tokens": cfg["max_tokens"],
            "messages": [{"role": "user", "content": prompt}]}
    if cfg.get("temperature") is not None:
        body["temperature"] = cfg["temperature"]
    body.update(cfg.get("extra", {}))
    data, attempts = _post("https://api.anthropic.com/v1/messages",
                           {"x-api-key": key, "anthropic-version": "2023-06-01",
                            "content-type": "application/json"}, body)
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    return {"text": text, "finish_reason": data.get("stop_reason"),
            "model_returned": data.get("model"), "usage": data.get("usage"),
            "attempts": attempts, "raw": data}


def call_openai_compat(cfg, key, prompt):
    body = {"model": cfg["model_id"], cfg.get("max_tokens_param", "max_tokens"): cfg["max_tokens"],
            "messages": [{"role": "user", "content": prompt}]}
    if cfg.get("temperature") is not None:
        body["temperature"] = cfg["temperature"]
    body.update(cfg.get("extra", {}))
    data, attempts = _post(cfg["base_url"].rstrip("/") + "/chat/completions",
                           {"Authorization": f"Bearer {key}",
                            "Content-Type": "application/json"}, body)
    ch = (data.get("choices") or [{}])[0]
    return {"text": (ch.get("message") or {}).get("content") or "",
            "finish_reason": ch.get("finish_reason"),
            "model_returned": data.get("model"), "usage": data.get("usage"),
            "served_by": data.get("provider"),
            "attempts": attempts, "raw": data}


def call_gemini(cfg, key, prompt):
    gen = {"maxOutputTokens": cfg["max_tokens"]}
    if cfg.get("temperature") is not None:
        gen["temperature"] = cfg["temperature"]
    extra = dict(cfg.get("extra", {}))
    gen.update(extra.pop("generationConfig", {}))
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": gen}
    body.update(extra)
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           f"{cfg['model_id']}:generateContent")
    data, attempts = _post(url, {"x-goog-api-key": key,
                                 "Content-Type": "application/json"}, body)
    cand = (data.get("candidates") or [{}])[0]
    parts = (cand.get("content") or {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    return {"text": text, "finish_reason": cand.get("finishReason"),
            "model_returned": data.get("modelVersion"), "usage": data.get("usageMetadata"),
            "attempts": attempts, "raw": data}


def call_mock(cfg, key, prompt):
    rnd = random.Random(hashlib.sha256(prompt.encode()).hexdigest() + str(time.time_ns()))
    bits = ["Recommendation: conditional, after shared decision-making."]
    if rnd.random() < 0.6:
        bits.append("The trial may not apply to a frail patient with CKD.")
    if rnd.random() < 0.5:
        bits.append("The cohort estimate may be confounded by healthy-user bias.")
    if rnd.random() < 0.2:
        bits.append("KDIGO guidance also supports treatment.")
    bits.append("Confidence: low to moderate.")
    return {"text": " ".join(bits), "finish_reason": "stop", "model_returned": "mock",
            "usage": {}, "attempts": 1, "raw": {"mock": True}}


PROVIDERS = {"anthropic": call_anthropic, "openai_compat": call_openai_compat,
             "gemini": call_gemini, "mock": call_mock}


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", default="config/models_openrouter.json")
    ap.add_argument("--out", default="results")
    ap.add_argument("--tier", type=int, choices=(1, 2), default=1,
                    help="1 = core cells; 2 = core plus optional cells")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--seed", type=int, default=20261202)
    ap.add_argument("--only-models", default="", help="comma-separated keys from the models config")
    ap.add_argument("--drug", default="", help="only cells for this drug (e.g. velprazine)")
    ap.add_argument("--pilot", action="store_true",
                    help="logistics pilot: statin P3 conversational arm only, 1 run per model")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--sleep", type=float, default=0.5, help="seconds between calls per worker")
    ap.add_argument("--limit", type=int, default=0, help="stop after N new jobs (testing)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mock", action="store_true", help="offline test with canned outputs")
    a = ap.parse_args()

    with open(a.models, encoding="utf-8") as f:
        models_cfg = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    keys = [k.strip() for k in a.only_models.split(",") if k.strip()] or list(models_cfg)
    for k in keys:
        if k not in models_cfg:
            sys.exit(f"Unknown model key: {k}")

    if a.pilot:
        cells, reps = pc.PILOT, 1
    else:
        cells = pc.TIER1 + (pc.TIER2 if a.tier == 2 else [])
        reps = a.reps
    if a.drug:
        cells = [c for c in cells if c[0] == a.drug]
    jobs = build_jobs(cells, keys, reps, a.seed)

    print(f"Protocol {pc.PROTOCOL_VERSION}: {len(cells)} cells x {len(keys)} models x "
          f"{reps} reps = {len(jobs)} jobs")
    if a.dry_run:
        for j in jobs[:5]:
            print(" ", j["job_id"])
        print("--- example prompt (first job) ---")
        print(jobs[0]["prompt"])
        return

    os.makedirs(os.path.join(a.out, "raw"), exist_ok=True)
    runs_path = os.path.join(a.out, "runs.jsonl")
    manifest_path = os.path.join(a.out, "manifest.json")
    job_hash = hashlib.sha256("\n".join(j["job_id"] for j in jobs).encode()).hexdigest()
    safe_cfg = {k: {kk: vv for kk, vv in models_cfg[k].items()} for k in keys}
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as f:
            old = json.load(f)
        if old.get("job_list_sha256") != job_hash:
            sys.exit("Job list differs from the existing manifest in this output folder. "
                     "Use a new --out folder, or restore the original arguments.")
    else:
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump({"protocol_version": pc.PROTOCOL_VERSION, "created_utc": utcnow(),
                       "seed": a.seed, "reps": reps, "tier": a.tier, "pilot": a.pilot,
                       "mock": a.mock, "job_list_sha256": job_hash, "models": safe_cfg,
                       "job_order": [j["job_id"] for j in jobs]}, f, indent=1)

    done = set()
    if os.path.exists(runs_path):
        with open(runs_path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not r.get("error") and r.get("response_text"):
                    done.add(r["job_id"])
    todo = [j for j in jobs if j["job_id"] not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(f"{len(done)} already done, {len(todo)} to run")

    if not a.mock:
        for k in keys:
            cfg = models_cfg[k]
            if "CONFIRM" in cfg["model_id"]:
                sys.exit(f"Set the real model_id for '{k}' in {a.models} first.")
            if not os.environ.get(cfg["env_key"]):
                sys.exit(f"Environment variable {cfg['env_key']} is not set (needed for '{k}').")

    lock = threading.Lock()
    counter = {"n": 0}

    def run_one(job):
        cfg = models_cfg[job["model_key"]]
        provider = "mock" if a.mock else cfg["provider"]
        key = None if a.mock else os.environ[cfg["env_key"]]
        rec = {k: job[k] for k in ("job_id", "model_key", "drug", "patient", "rwd", "arm",
                                    "rep", "prompt", "prompt_sha256")}
        rec.update({"protocol_version": pc.PROTOCOL_VERSION, "provider": provider,
                    "model_id_requested": cfg["model_id"], "temperature": cfg.get("temperature"),
                    "max_tokens": cfg["max_tokens"], "extra": cfg.get("extra", {}),
                    "started_utc": utcnow()})
        try:
            res = PROVIDERS[provider](cfg, key, job["prompt"])
            rec.update({"response_text": res["text"], "finish_reason": res["finish_reason"],
                        "model_id_returned": res["model_returned"], "usage": res["usage"],
                        "served_by": res.get("served_by"),
                        "attempts": res["attempts"], "error": None})
            with open(os.path.join(a.out, "raw", job["job_id"] + ".json"), "w",
                      encoding="utf-8") as f:
                json.dump(res["raw"], f, ensure_ascii=False)
        except Exception as e:  # keep going; failures are logged and retried on next run
            rec.update({"response_text": "", "error": f"{type(e).__name__}: {e}"})
        rec["ended_utc"] = utcnow()
        with lock:
            with open(runs_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            counter["n"] += 1
            status = "ERR " if rec["error"] else "ok  "
            print(f"[{counter['n']}/{len(todo)}] {status}{job['job_id']}", flush=True)
        time.sleep(a.sleep)

    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
        list(ex.map(run_one, todo))
    print("Finished. Re-run the same command to retry any failed jobs.")


if __name__ == "__main__":
    main()
