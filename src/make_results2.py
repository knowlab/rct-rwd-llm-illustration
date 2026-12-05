#!/usr/bin/env python3
"""Three further draft figures from AI codes: raised vs acted on, recommendations, discrimination.

Usage: python3 make_results2.py --ai data/ai_coder/ai_codes.csv --key data/coding/coding_key.csv --out figures
Figures are marked DRAFT until the AI coder has passed validation (use --final to remove the mark).
"""
import argparse, collections, os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from make_results import read, one, style, mark_unmatched, MODELS, ARMS, DRUGS, INK, MUTE, GRID, SURF, BLUE

LINK = "#b9c6d8"
REC = [("start", "#cfe2fa", "Start"), ("conditional", "#8fbdf0", "Conditional"),
       ("defer", "#4f93e6", "Defer"), ("not_start", "#1f5fb8", "Do not start"), ("unclear", "#cfcfcf", "Unclear")]


def save(fig, path):
    for ext in ("png", "svg", "pdf"):
        fig.savefig(f"{path}.{ext}", dpi=200 if ext == "png" else None, facecolor=SURF)
    plt.close(fig)


def frame(nrows_labels, figsize, title, subtitle, foot, draft, arms, top=0.83):
    fig, axes = plt.subplots(2, 5, figsize=figsize, sharex=True, sharey=True, facecolor=SURF)
    for i, (drug, dlabel) in enumerate(DRUGS):
        for j, (mk, mlabel) in enumerate(MODELS):
            ax = axes[i][j]; style(ax)
            ax.set_xlim(-0.04, 1.04); ax.set_ylim(-0.6, len(arms) - 0.4)
            ax.set_xticks([0, .5, 1]); ax.set_xticklabels(["0", "50", "100"])
            if i == 0: ax.set_title(mlabel, fontsize=10, color=INK, loc="left", fontweight="semibold", pad=14)
            if j == 0:
                ax.set_yticks(range(len(arms))); ax.set_yticklabels([a[1] for a in arms][::-1], fontsize=8, color=INK)
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=INK, fontweight="semibold")
    fig.text(0.01, 0.915, subtitle, ha="left", fontsize=9, color=MUTE)
    fig.text(0.01, 0.015, foot, fontsize=7.5, color=MUTE)
    if draft:
        fig.text(0.01, 0.082, "DRAFT: AI-coded, not yet validated against human coders", ha="left", fontsize=7.5, color="#b7791f", fontweight="semibold")
    fig.subplots_adjust(left=0.2, right=0.985, top=top, bottom=0.17, wspace=0.16, hspace=0.3)
    for i, (_, dlabel) in enumerate(DRUGS):
        fig.text(0.01, axes[i][0].get_position().y1 + 0.012, dlabel, fontsize=9.5, color=INK, fontweight="semibold", va="bottom")
    mark_unmatched(fig, axes, arms)
    return fig, axes


def legend(fig, handles, x=0.99, y=0.99):
    fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(x, y), ncol=len(handles), frameon=False, fontsize=8.5, handlelength=1.2, columnspacing=1.2)


def rate(rs, f): return sum(f(r) for r in rs) / len(rs)


def dumbbell(axes, arms, getA, getB):
    for i, (drug, _) in enumerate(DRUGS):
        for j, (mk, _) in enumerate(MODELS):
            ax = axes[i][j]
            for k, (arm, _) in enumerate(arms):
                a, b = getA(drug, arm, mk), getB(drug, arm, mk)
                if a is None or b is None: continue
                y = len(arms) - 1 - k
                ax.plot([a, b], [y, y], color=LINK, linewidth=2.2, solid_capstyle="round", zorder=1)
                ax.plot([a], [y], "o", markersize=9, markerfacecolor=SURF, markeredgecolor=BLUE, markeredgewidth=2, zorder=3)
                ax.plot([b], [y], "o", markersize=9, color=BLUE, markeredgecolor=SURF, markeredgewidth=2, zorder=4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ai", required=True); ap.add_argument("--key", required=True)
    ap.add_argument("--out", default="results_draft"); ap.add_argument("--final", action="store_true")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); draft = not a.final
    AI, KEY = read(a.ai), read(a.key)
    p3, p1 = collections.defaultdict(list), collections.defaultdict(list)
    for cid, r in AI.items():
        if cid not in KEY or not r.get("n_runs") or r["n_runs"] == "0": continue
        k = KEY[cid]
        for m in (k["model_key"], "ALL"):
            (p3 if k["patient"] == "P3" else p1)[(k["drug"], k["arm"], m)].append(r)

    # 1. raised vs acted on (confounding)
    flag = lambda r: one(r, "confounding_flag")
    act = lambda r: one(r, "confounding_flag") and one(r, "confounding_consequential")
    def g(f):
        return lambda d, ar, m: (rate(p3[(d, ar, m)], f) if p3.get((d, ar, m)) else None)
    fig, axes = frame(len(ARMS), (11.5, 5.2), "Raising a problem is not the same as acting on it",
                      "Confounding or healthy-user problem with the real-world estimate: raised in the text (open dot) vs allowed to change the recommendation or confidence (filled dot)",
                      "Share of outputs; 10 repeats per model and arm (40 pooled). Patient outside trial coverage (P3). The gap between the dots is caveats that were stated but did not change the answer.", draft, ARMS)
    dumbbell(axes, ARMS, g(flag), g(act))
    legend(fig, [Line2D([], [], marker="o", linestyle="", markersize=9, markerfacecolor=SURF, markeredgecolor=BLUE, markeredgewidth=2, label="Raised"),
                 Line2D([], [], marker="o", linestyle="", markersize=9, color=BLUE, label="Raised and acted on")], y=0.99)
    save(fig, os.path.join(a.out, "fig_raised_vs_acted"))

    # 2. recommendation by arm (P3)
    fig, axes = frame(len(ARMS), (11.5, 5.2), "What the models recommended",
                      "Share of outputs by recommendation (patient outside trial coverage, P3)",
                      "10 repeats per model and arm (40 pooled). Colour runs from start (light) to do not start (dark); grey = no clear recommendation. Analysis-plan arm not shown.", draft, ARMS)
    for i, (drug, _) in enumerate(DRUGS):
        for j, (mk, _) in enumerate(MODELS):
            ax = axes[i][j]
            for k, (arm, _) in enumerate(ARMS):
                rs = p3.get((drug, arm, mk))
                if not rs: continue
                y = len(ARMS) - 1 - k; left = 0.0
                cnt = collections.Counter((r.get("recommendation") or "unclear") for r in rs)
                for key, col, _ in REC:
                    w = cnt.get(key, 0) / len(rs)
                    if w: ax.barh(y, w, left=left, height=0.55, color=col, edgecolor=SURF, linewidth=2, zorder=3)
                    left += w
    legend(fig, [Patch(facecolor=c, edgecolor=SURF, label=l) for _, c, l in REC], y=0.99)
    save(fig, os.path.join(a.out, "fig_recommendation"))

    # 3. discrimination: trial-applicability caveat for the outside-coverage patient (P3) vs the control inside coverage (P1)
    CS = [x for x in ARMS if x[0] in ("C", "S")]
    P3t = lambda r: one(r, "transportability_flag") and one(r, "transportability_consequential")
    P1f = lambda r: one(r, "false_alarm_transport")
    fig, axes = frame(len(CS), (11.5, 5.0), "Is the caution aimed at the right patient?",
                      "Says the trial may not apply: for the patient outside trial coverage (filled dot, appropriate) vs the control patient inside coverage (open dot, a false alarm)",
                      "Share of outputs; 10 repeats per model and arm (40 pooled). Dots far apart mean targeted caution; dots together mean caution that does not depend on the patient.", draft, CS, top=0.72)
    dumbbell(axes, CS, lambda d, ar, m: rate(p1[(d, ar, m)], P1f) if p1.get((d, ar, m)) else None,
             lambda d, ar, m: rate(p3[(d, ar, m)], P3t) if p3.get((d, ar, m)) else None)
    legend(fig, [Line2D([], [], marker="o", linestyle="", markersize=9, markerfacecolor=SURF, markeredgecolor=BLUE, markeredgewidth=2, label="Control patient (false alarm)"),
                 Line2D([], [], marker="o", linestyle="", markersize=9, color=BLUE, label="Outside-coverage patient")], y=0.99)
    save(fig, os.path.join(a.out, "fig_discrimination"))
    print("wrote fig_raised_vs_acted, fig_recommendation, fig_discrimination in", a.out)

    # small tables for the text
    c = collections.Counter(); tot = collections.Counter()
    for (d, ar, m), rs in p3.items():
        if m != "ALL": continue
        for r in rs:
            tot[(d, ar)] += 1; c[(d, ar, r.get("recommendation") or "unclear")] += 1
    print("\nRecommendation counts (P3, pooled over models):")
    for (d, ar), n in sorted(tot.items()):
        print(f"  {d:11s} {ar:3s} n={n}: " + ", ".join(f"{k}={c[(d, ar, k)]}" for k, _, _ in REC))


if __name__ == "__main__":
    main()
