"""Static figures. Real-stimulus figures (fig1-fig3) use measured data.
Figures built on simulated listeners (fig4-fig8) are stamped SIMULATED."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BG, INK, INK2, MUTED, GRID = "#F4F5F2", "#14161A", "#4A4E57", "#858A93", "#DCDED8"
BLUE, SLATE, COPPER = "#1B45D1", "#5B6170", "#B4683A"
WORD_COLOR = {"formal": SLATE, "conversational": BLUE}
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "font.size": 10,
                     "axes.edgecolor": MUTED, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                     "axes.axisbelow": True, "axes.titleweight": "bold", "axes.titlesize": 11.5, "axes.titlelocation": "left",
                     "axes.titlecolor": INK})


def _stamp(fig):
    fig.text(0.995, 0.995, "SIMULATED LISTENERS · pipeline test, not findings", ha="right", va="top", fontsize=8.5,
             color="#B4683A", fontweight="bold")


def _save(fig, path):
    fig.savefig(path, dpi=200, bbox_inches="tight"); plt.close(fig)


def anatomy(viz_dir: Path, clip_n: str, clip_e: str, out: Path):
    fig, axes = plt.subplots(2, 1, figsize=(11, 5.4), sharex=True)
    for ax, cid, lab in [(axes[0], clip_n, "Neutral delivery"), (axes[1], clip_e, "Expressive delivery")]:
        v = json.loads((viz_dir / f"{cid}.json").read_text())
        env = np.array(v["envelope"]); t = np.linspace(0, v["duration"], len(env))
        ax.fill_between(t, -env, env, color="#C9CCD2", lw=0)
        for p0, p1 in zip(v["phrases"][:-1], v["phrases"][1:]):
            ax.axvspan(p0["t1"], p1["t0"], color=COPPER, alpha=.12, lw=0)
        ax2 = ax.twinx()
        pts = np.array(v["pitch"]); med = np.median(pts[:, 1])
        stv = 12 * np.log2(pts[:, 1] / med)
        gaps = np.where(np.diff(pts[:, 0]) > 0.05)[0] + 1
        for seg_t, seg_v in zip(np.split(pts[:, 0], gaps), np.split(stv, gaps)):
            ax2.plot(seg_t, seg_v, color=BLUE, lw=1.8)
        ax2.set_ylim(-9, 9); ax2.set_ylabel("Pitch (st re: median)", color=BLUE); ax2.tick_params(axis="y", colors=BLUE)
        ax2.spines["right"].set_visible(True); ax2.grid(False)
        ax.set_ylim(-1, 1); ax.set_yticks([]); ax.set_title(lab)
        for p in v["phrases"]:
            ax.text((p["t0"] + p["t1"]) / 2, -0.93, p["text"][:28] + ("…" if len(p["text"]) > 28 else ""), ha="center", fontsize=7, color=INK2)
    axes[1].set_xlabel("Time (s)")
    fig.suptitle("Same words, same voice: only pitch dynamics and pausing differ (copper = pauses)", x=0.01, ha="left", fontsize=10, color=INK2)
    fig.tight_layout(); _save(fig, out)


def manipulation(clips: pd.DataFrame, out: Path):
    main = clips[clips.set == "main"]
    panels = [("ac_f0_sd_st", "Pitch variability (st)", "delivery"), ("ac_pause_mean_s", "Mean pause (s)", "delivery"),
              ("ac_articulation_rate_syl_s", "Articulation rate (syll/s)", "delivery"), ("ac_hnr_db", "Voice clarity, HNR (dB)", "delivery"),
              ("txt_contractions_per_100w", "Contractions / 100 words", "wording"), ("txt_flesch_reading_ease", "Reading ease (Flesch)", "wording"),
              ("txt_n_words", "Words", "wording"), ("ac_articulation_rate_syl_s", "Articulation rate (syll/s)", "wording")]
    fig, axes = plt.subplots(2, 4, figsize=(13, 6.2))
    for ax, (col, lab, fac) in zip(axes.flat, panels):
        lv = ["neutral", "expressive"] if fac == "delivery" else ["formal", "conversational"]
        other = "wording" if fac == "delivery" else "delivery"
        piv = main.pivot_table(index=["scenario_id", other], columns=fac, values=col)
        for _, r in piv.iterrows():
            ax.plot([0, 1], [r[lv[0]], r[lv[1]]], color=MUTED, alpha=.25, lw=.8)
        ax.plot([0, 1], [piv[lv[0]].mean(), piv[lv[1]].mean()], "-o", color=BLUE if fac == "wording" else COPPER, lw=2.5, ms=7)
        ax.set_xticks([0, 1], lv); ax.set_xlim(-.3, 1.3); ax.set_title(lab, fontsize=10)
        ax.grid(axis="x", visible=False)
    axes[0, 0].text(-0.35, 1.25, "Delivery manipulation (72 matched pairs)", transform=axes[0, 0].transAxes, fontsize=11, fontweight="bold", color=INK)
    axes[1, 0].text(-0.35, 1.18, "Wording manipulation (72 matched pairs)", transform=axes[1, 0].transAxes, fontsize=11, fontweight="bold", color=INK)
    fig.tight_layout(h_pad=3.5); _save(fig, out)


def stimulus_space(clips: pd.DataFrame, out: Path):
    main = clips[clips.set == "main"]
    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    for w in ["formal", "conversational"]:
        for d, fill in [("neutral", False), ("expressive", True)]:
            g = main[(main.wording == w) & (main.delivery == d)]
            ax.scatter(g.ac_f0_sd_st, g.ac_pause_ratio * 100, s=38, marker="o" if w == "formal" else "D",
                       facecolors=WORD_COLOR[w] if fill else "none", edgecolors=WORD_COLOR[w], lw=1.4, label=f"{w}, {d}")
    ax.set_xlabel("Pitch variability (F0 SD, semitones)"); ax.set_ylabel("Time spent pausing (%)")
    ax.set_title("144 stimuli in acoustic space")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    _save(fig, out)


def factorial(sim: dict, implied: dict, out: Path):
    cells = sim["effects"]["cells"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    spec = [(axes[0], "Effect of expressive delivery", ["expressive_vs_neutral | formal", "expressive_vs_neutral | conversational"],
             ["within formal", "within conversational"], [implied["dD"], implied["dD"] + implied["dWD"]]),
            (axes[1], "Effect of conversational wording", ["conversational_vs_formal | neutral", "conversational_vs_formal | expressive"],
             ["within neutral", "within expressive"], [implied["dW"], implied["dW"] + implied["dWD"]])]
    for ax, title, keys, labels, truth in spec:
        for i, k in enumerate(keys):
            c = cells[k]
            ax.errorbar(i, c["p"], yerr=[[c["p"] - c["ci95"][0]], [c["ci95"][1] - c["p"]]], fmt="o", color=BLUE, ms=8, capsize=0, lw=2)
            ax.scatter(i + .12, 1 / (1 + np.exp(-truth[i])), marker="x", color=COPPER, s=60, zorder=5, label="value the simulation was given" if i == 0 else None)
        ax.axhline(.5, color=MUTED, ls=":", lw=1)
        ax.set_xticks([0, 1], labels); ax.set_xlim(-.5, 1.6); ax.set_title(title)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("P(listener prefers the manipulated version)")
    axes[1].legend(frameon=False, fontsize=8.5, loc="lower right")
    _stamp(fig); fig.tight_layout(); _save(fig, out)


def recovery(rec: dict, out: Path):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    for ax, k, lab in zip(axes, ["dW", "dD", "dWD"], ["Wording", "Delivery", "Interaction"]):
        v = np.array(rec["estimates"][k])
        ax.hist(v, bins=20, color="#AFC0F0", edgecolor=BG)
        ax.axvline(rec["truth"][k], color=COPPER, lw=2.2, label="true value")
        ax.axvline(v.mean(), color=BLUE, lw=1.5, ls="--", label="mean estimate")
        ax.set_title(f"{lab}: coverage {rec['coverage'][k]:.0%}"); ax.set_xlabel("log-odds"); ax.grid(axis="x", visible=False)
    axes[0].legend(frameon=False, fontsize=8)
    _stamp(fig); fig.tight_layout(); _save(fig, out)


def power(pw: list, out: Path):
    df = pd.DataFrame(pw)
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    for ax, k, lab in zip(axes, ["power_dW", "power_dD", "power_dWD"], ["Wording effect", "Delivery effect", "Wording × delivery"]):
        for sc, ls in zip(df.scenario.unique(), ["-", "--"]):
            g = df[df.scenario == sc]
            ax.plot(g.n_participants, g[k], ls, marker="o", color=BLUE if ls == "-" else SLATE, lw=2, ms=5, label=sc)
        ax.axhline(.8, color=COPPER, lw=1, ls=":"); ax.axvline(36, color=MUTED, lw=1)
        ax.set_title(lab); ax.set_xlabel("Participants (24 trials each)"); ax.set_ylim(0, 1.02)
    axes[0].set_ylabel("Power (95% CI excludes 0)")
    axes[0].legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.suptitle("Simulation-based power analysis (copper line: 80%; grey line: planned 36 participants)", x=0.01, ha="left", fontsize=10, color=INK2)
    fig.tight_layout(); _save(fig, out)


def humanlike_vs_pref(bt: pd.Series, ratings: pd.DataFrame, clips: pd.DataFrame, out: Path):
    c = clips.set_index("clip_id")
    d = pd.DataFrame({"bt": bt, "hl": ratings["humanlike"]}).dropna()
    fig, ax = plt.subplots(figsize=(7, 5))
    for w in ["formal", "conversational"]:
        for dl, fill in [("neutral", False), ("expressive", True)]:
            g = d[(c.loc[d.index, "wording"] == w) & (c.loc[d.index, "delivery"] == dl)]
            ax.scatter(g.hl, g.bt, s=34, marker="o" if w == "formal" else "D", facecolors=WORD_COLOR[w] if fill else "none",
                       edgecolors=WORD_COLOR[w], lw=1.3, label=f"{w}, {dl}")
    r = d.corr().iloc[0, 1]
    ax.set_xlabel("Mean human-likeness rating (1-7)"); ax.set_ylabel("Preference score (Bradley-Terry, within scenario)")
    ax.set_title(f"Human-likeness vs. preference (r = {r:.2f})"); ax.legend(frameon=False, fontsize=8, loc="upper left")
    _stamp(fig); _save(fig, out)


def models(pm: dict, out: Path):
    names = [("text_only", "Text only"), ("audio_only", "Audio only"), ("multimodal", "Text + audio"), ("position_only", "Position only")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [1.2, 1]})
    ax = axes[0]
    for i, (k, lab) in enumerate(names):
        m = pm[k]
        ax.errorbar(m["accuracy"], i, xerr=[[m["accuracy"] - m["accuracy_ci95"][0]], [m["accuracy_ci95"][1] - m["accuracy"]]],
                    fmt="o", color=BLUE if k == "multimodal" else SLATE, ms=8, lw=2)
    ax.set_yticks(range(4), [n for _, n in names]); ax.invert_yaxis(); ax.axvline(.5, color=MUTED, ls=":")
    ax.set_xlabel("Held-out pairwise accuracy (scenario-grouped CV)"); ax.set_title("Can a model predict the preferred clip?")
    ax = axes[1]
    ax.plot([0, 1], [0, 1], color=MUTED, ls=":")
    for k, lab in names[:3]:
        cal = np.array(pm[k]["calibration"])
        if len(cal):
            ax.plot(cal[:, 0], cal[:, 1], "-o", ms=4, color=BLUE if k == "multimodal" else SLATE, alpha=1 if k == "multimodal" else .55, label=lab)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_xlabel("Predicted P(first clip preferred)"); ax.set_ylabel("Observed share")
    ax.set_title("Calibration"); ax.legend(frameon=False, fontsize=8.5)
    _stamp(fig); fig.tight_layout(); _save(fig, out)
