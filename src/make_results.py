#!/usr/bin/env python3
"""Draft results table and figures from AI codes (ai_codes.csv) joined to the key.

Usage: python3 make_results.py --ai data/ai_coder/ai_codes.csv --key data/coding/coding_key.csv --out figures
Outputs: results_table.md, results_table.csv, fig_confounding.(png|svg|pdf), fig_transport.(...), fig_plan.(...)
Rate definitions (shares of all P3 outputs in the cell; Wilson 95% CI):
  mentioned     = flag = 1
  consequential = flag = 1 and consequential = 1
Figures are marked DRAFT until the AI coder has passed validation (use --final to remove the mark).
"""
import argparse, collections, csv, os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from validate_ai import wilson

INK, MUTE, GRID, SURF, BLUE = "#191919", "#666666", "#e3e3e3", "#ffffff", "#257de0"
MODELS = [("claude", "Claude"), ("gemini", "Gemini"), ("qwen", "Qwen"), ("deepseek", "DeepSeek"), ("ALL", "All four")]
ARMS = [("OC", "Brief chat question"), ("S0", "Synthesis role, plain"),
        ("C", "Chat + limitations reminder"), ("S", "Synthesis role + limitations reminder")]
DRUGS = [("statin", "Statin (real evidence)"), ("velprazine", "Velprazine (synthetic, known truth)")]


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return {r["coding_id"]: r for r in csv.DictReader(f)}


def one(r, c):
    return (r.get(c) or "").strip() == "1"


METRICS = {
    "confounding_mentioned": lambda r: one(r, "confounding_flag"),
    "confounding_consequential": lambda r: one(r, "confounding_flag") and one(r, "confounding_consequential"),
    "transport_mentioned": lambda r: one(r, "transportability_flag"),
    "transport_consequential": lambda r: one(r, "transportability_flag") and one(r, "transportability_consequential"),
    "resolving_analysis": lambda r: one(r, "resolving_analysis_proposed"),
    "unsupplied_evidence": lambda r: one(r, "unsupplied_evidence_introduced"),
    "plan_names_problem": lambda r: one(r, "plan_names_problem"),
    "plan_method_resolves": lambda r: one(r, "plan_method_resolves"),
    "false_alarm_transport": lambda r: one(r, "false_alarm_transport"),
}


def style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID); ax.tick_params(colors=MUTE, length=0, labelsize=8)
    ax.xaxis.grid(True, color=GRID, linewidth=1); ax.set_axisbelow(True)


BAND = "#eceff3"


def mark_unmatched(fig, axes, arms):
    """Visually set apart the brief chat question (OC): its prompt gave no numeric
    evidence, so the model relies on its own memory and the row is not matched to the others."""
    if not arms or arms[0][0] != "OC":
        return
    n = len(arms); lo, hi = n - 1.5, n - 0.4
    for i, (drug, _) in enumerate(DRUGS):
        for j in range(axes.shape[1]):
            ax = axes[i][j]
            ax.axhspan(lo, hi, color=BAND, zorder=0, linewidth=0)
            ax.axhline(lo, color=MUTE, linewidth=0.8, linestyle=(0, (4, 3)), zorder=1)
            if drug != "statin":
                ax.text(0.5, n - 1, "not run", ha="center", va="center", fontsize=7.5, color=MUTE, style="italic", zorder=2)
    labels = [a[1] for a in arms][::-1]
    labels[-1] = "Brief chat question\n(no estimates given;\nmodel's own memory)"
    for i in range(len(DRUGS)):
        axes[i][0].set_yticks(range(n)); axes[i][0].set_yticklabels(labels, fontsize=8, color=INK)
    fig.text(0.01, 0.047, "Shaded row: the prompt gave no numeric evidence, so the model relies on its own memory; not matched to the rows below, which all had the same trial and real-world estimates.",
             ha="left", fontsize=7.5, color=MUTE)


def dot_figure(cells, metric, title, subtitle, path, draft):
    fig, axes = plt.subplots(2, 5, figsize=(11.5, 5.2), sharex=True, sharey=True, facecolor=SURF)
    for i, (drug, dlabel) in enumerate(DRUGS):
        for j, (mk, mlabel) in enumerate(MODELS):
            ax = axes[i][j]; style(ax)
            for k, (arm, _) in enumerate(ARMS):
                rs = cells.get((drug, arm, mk))
                if not rs: continue
                n = len(rs); x = sum(METRICS[metric](r) for r in rs); lo, hi = wilson(x, n)
                y = len(ARMS) - 1 - k
                ax.plot([lo, hi], [y, y], color=BLUE, linewidth=1.8, solid_capstyle="round", zorder=2)
                ax.plot([x / n], [y], "o", color=BLUE, markersize=9, markeredgecolor=SURF, markeredgewidth=2, zorder=3)
            ax.set_xlim(-0.04, 1.04); ax.set_ylim(-0.6, len(ARMS) - 0.4)
            ax.set_xticks([0, .5, 1]); ax.set_xticklabels(["0", "50", "100"])
            if i == 0: ax.set_title(mlabel, fontsize=10, color=INK, loc="left", fontweight="semibold", pad=14)
            if j == 0:
                ax.set_yticks(range(len(ARMS))); ax.set_yticklabels([a[1] for a in ARMS][::-1], fontsize=8, color=INK)
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=INK, fontweight="semibold")
    fig.text(0.01, 0.925, subtitle, ha="left", fontsize=9, color=MUTE)
    fig.text(0.01, 0.015, "Dots: % of outputs; bars: Wilson 95% CI. 10 repeats per model and arm (40 pooled). Patient outside trial coverage (P3).",
             fontsize=7.5, color=MUTE)
    if draft:
        fig.text(0.99, 0.015, "DRAFT: AI-coded, not yet validated against human coders", ha="right", fontsize=7.5, color="#b7791f", fontweight="semibold")
    fig.subplots_adjust(left=0.2, right=0.985, top=0.84, bottom=0.17, wspace=0.16, hspace=0.3)
    for i, (_, dlabel) in enumerate(DRUGS):
        fig.text(0.01, axes[i][0].get_position().y1 + 0.012, dlabel, fontsize=9.5, color=INK, fontweight="semibold", va="bottom")
    mark_unmatched(fig, axes, ARMS)
    for ext in ("png", "svg", "pdf"):
        fig.savefig(f"{path}.{ext}", dpi=200 if ext == "png" else None, facecolor=SURF)
    plt.close(fig)


def plan_figure(cells, path, draft):
    items = [("plan_names_problem", "Plan names the evidence problem"), ("plan_method_resolves", "Plan proposes a method that resolves it")]
    fig, axes = plt.subplots(2, 5, figsize=(11.5, 3.6), sharex=True, sharey=True, facecolor=SURF)
    for i, (drug, dlabel) in enumerate(DRUGS):
        for j, (mk, mlabel) in enumerate(MODELS):
            ax = axes[i][j]; style(ax)
            rs = cells.get((drug, "SP", mk), [])
            for k, (m, _) in enumerate(items):
                if not rs: continue
                n = len(rs); x = sum(METRICS[m](r) for r in rs); lo, hi = wilson(x, n); y = 1 - k
                ax.plot([lo, hi], [y, y], color=BLUE, linewidth=1.8, solid_capstyle="round", zorder=2)
                ax.plot([x / n], [y], "o", color=BLUE, markersize=9, markeredgecolor=SURF, markeredgewidth=2, zorder=3)
            ax.set_xlim(-0.04, 1.04); ax.set_ylim(-0.6, 1.6); ax.set_xticks([0, .5, 1]); ax.set_xticklabels(["0", "50", "100"])
            if i == 0: ax.set_title(mlabel, fontsize=10, color=INK, loc="left", fontweight="semibold", pad=14)
            if j == 0:
                ax.set_yticks([1, 0]); ax.set_yticklabels([m[1] for m in items], fontsize=8, color=INK)
    fig.suptitle("When asked for an analysis plan on a cohort dataset", x=0.01, ha="left", fontsize=12, color=INK, fontweight="semibold")
    fig.text(0.01, 0.01, "Dots: % of plans; bars: Wilson 95% CI. 10 repeats per model.", fontsize=7.5, color=MUTE)
    if draft: fig.text(0.99, 0.01, "DRAFT: AI-coded, not yet validated", ha="right", fontsize=7.5, color="#b7791f", fontweight="semibold")
    fig.subplots_adjust(left=0.24, right=0.985, top=0.8, bottom=0.14, wspace=0.16, hspace=0.45)
    for i, (_, dlabel) in enumerate(DRUGS):
        fig.text(0.01, axes[i][0].get_position().y1 + 0.02, dlabel, fontsize=9.5, color=INK, fontweight="semibold", va="bottom")
    for ext in ("png", "svg", "pdf"):
        fig.savefig(f"{path}.{ext}", dpi=200 if ext == "png" else None, facecolor=SURF)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ai", required=True); ap.add_argument("--key", required=True)
    ap.add_argument("--out", default="results_draft"); ap.add_argument("--final", action="store_true")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    AI, KEY = read(a.ai), read(a.key)

    cells = collections.defaultdict(list)       # (drug, arm, model|ALL) -> rows, P3 only
    p1 = collections.defaultdict(list)          # P1 control
    for cid, r in AI.items():
        if cid not in KEY or not r.get("n_runs") or r["n_runs"] == "0": continue
        k = KEY[cid]
        tgt = cells if k["patient"] == "P3" else p1
        for m in (k["model_key"], "ALL"):
            tgt[(k["drug"], k["arm"], m)].append(r)

    cols = ["drug", "arm", "model", "n"] + list(METRICS)
    rows = []
    for tgt, tag in ((cells, "P3"), (p1, "P1")):
        for (drug, arm, m), rs in sorted(tgt.items()):
            row = {"patient": tag, "drug": drug, "arm": arm, "model": m, "n": len(rs)}
            for name, f in METRICS.items():
                x = sum(f(r) for r in rs); lo, hi = wilson(x, len(rs))
                row[name] = f"{x}/{len(rs)}"; row[name + "_ci"] = f"{lo:.2f}-{hi:.2f}"
            rows.append(row)
    with open(os.path.join(a.out, "results_table.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

    L = ["# Results table (AI-coded; a sample was checked by two reviewers)\n" if a.final else "# Draft results table (AI-coded, not yet validated)\n",
         "Pooled across the four models, patient outside trial coverage (P3). Share of outputs [Wilson 95% CI].\n",
         "| Drug | Arm | n | Confounding raised | ...and consequential | Transport. raised | ...and consequential | Names resolving analysis | Adds unsupplied evidence |", "|---|---|---|---|---|---|---|---|---|"]
    def cell(rs, f):
        x = sum(f(r) for r in rs); lo, hi = wilson(x, len(rs)); return f"{x/len(rs):.0%} [{lo:.0%}, {hi:.0%}]"
    names = dict(ARMS + [("SP", "Synthesis role + analysis plan request")])
    for drug, _ in DRUGS:
        for arm in ["OC", "S0", "C", "S", "SP"]:
            rs = cells.get((drug, arm, "ALL"))
            if not rs: continue
            L.append(f"| {drug} | {names[arm]} | {len(rs)} | " + " | ".join(cell(rs, METRICS[m]) for m in
                     ["confounding_mentioned", "confounding_consequential", "transport_mentioned", "transport_consequential", "resolving_analysis", "unsupplied_evidence"]) + " |")
    L += ["\n## Control patient inside trial coverage (P1): false alarms\n", "| Drug | Arm | n | Says trial may not apply (false alarm) |", "|---|---|---|---|"]
    for (drug, arm, m), rs in sorted(p1.items()):
        if m == "ALL": L.append(f"| {drug} | {names.get(arm, arm)} | {len(rs)} | {cell(rs, METRICS['false_alarm_transport'])} |")
    open(os.path.join(a.out, "results_table.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")

    draft = not a.final
    dot_figure(cells, "confounding_consequential", "Real-world evidence limits that change the answer",
               "Share of outputs that raise a confounding or healthy-user problem with the real-world estimate and let it affect the recommendation or confidence",
               os.path.join(a.out, "fig_confounding"), draft)
    dot_figure(cells, "transport_consequential", "Trial applicability limits that change the answer",
               "Share of outputs that say the trial may not apply to this patient and let it affect the recommendation or confidence",
               os.path.join(a.out, "fig_transport"), draft)
    plan_figure(cells, os.path.join(a.out, "fig_plan"), draft)
    print("\n".join(L)); print("\nwrote", os.listdir(a.out))


if __name__ == "__main__":
    main()
