#!/usr/bin/env python3
"""Draw the human-coded samples from the full coding set and write blinded sheets for them.

  development set (coded by the lead author alone; used to tune the AI coder's instructions)
  validation set  (coded blind by two humans; used to measure human-human and AI-human agreement)

The two sets are disjoint. Both reuse the coding_ids of the full set, so human and AI codes join
directly. Needs data/coding/coding_key.csv (stays with the study lead; the output folders do not contain it).

Usage: python3 make_human_sheets.py --coding coding --seed 20261202
"""
import argparse, csv, json, os, random, shutil, collections


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coding", default="coding")
    ap.add_argument("--seed", type=int, default=20261202)
    ap.add_argument("--val-per-cell", type=int, default=2, help="validation outputs per model x scenario x arm cell")
    ap.add_argument("--val-extra-velprazine-p3", type=int, default=1,
                    help="extra validation outputs per velprazine P3 cell (rare flags)")
    ap.add_argument("--dev-per-arm-cell", type=int, default=2, help="development outputs per scenario x arm cell")
    a = ap.parse_args()
    rnd = random.Random(a.seed)

    key = read(os.path.join(a.coding, "coding_key.csv"))
    by_cell = collections.defaultdict(list)
    for r in key:
        by_cell[(r["model_key"], r["drug"], r["patient"], r["rwd"], r["arm"])].append(r)

    val = []
    for cell, rows in sorted(by_cell.items()):
        n = a.val_per_cell + (a.val_extra_velprazine_p3 if (cell[1] == "velprazine" and cell[2] == "P3") else 0)
        val += rnd.sample(rows, min(n, len(rows)))
    val_ids = {r["coding_id"] for r in val}

    pool = collections.defaultdict(list)  # scenario x arm cell -> remaining outputs
    for r in key:
        if r["coding_id"] not in val_ids:
            pool[(r["drug"], r["patient"], r["rwd"], r["arm"])].append(r)
    dev = []
    for cell, rows in sorted(pool.items()):
        by_model = collections.defaultdict(list)
        for r in rows:
            by_model[r["model_key"]].append(r)
        models = rnd.sample(sorted(by_model), min(a.dev_per_arm_cell, len(by_model)))  # different models
        dev += [rnd.choice(by_model[m]) for m in models]
    dev_ids = {r["coding_id"] for r in dev}
    assert not (val_ids & dev_ids)

    sheets = {c: read(os.path.join(a.coding, f"coding_sheet_coder{c}.csv")) for c in ("A", "B")}
    for name, ids, seed_off in (("val", val_ids, 10), ("dev", dev_ids, 20)):
        out = f"{a.coding}_{name}"
        os.makedirs(out, exist_ok=True)
        for c, rows in sheets.items():
            sub = [r for r in rows if r["coding_id"] in ids]
            random.Random(a.seed + seed_off + (1 if c == "A" else 2)).shuffle(sub)
            with open(os.path.join(out, f"coding_sheet_coder{c}.csv"), "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader(); w.writerows(sub)
        for fn in ("scenarios.csv", "coding_codebook.md"):
            shutil.copy(os.path.join(a.coding, fn), os.path.join(out, fn))
        print(f"{name}: {len(ids)} outputs -> {out}/")

    with open(os.path.join(a.coding, "sample_manifest.json"), "w") as f:
        json.dump({"seed": a.seed, "validation": sorted(val_ids), "development": sorted(dev_ids)}, f, indent=1)
    cnt = collections.Counter(r["arm"] for r in val)
    print("validation by arm:", dict(cnt), "| by model:", dict(collections.Counter(r["model_key"] for r in val)))
    print("development by arm:", dict(collections.Counter(r["arm"] for r in dev)))


if __name__ == "__main__":
    main()
