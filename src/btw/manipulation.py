"""Manipulation check on the real stimuli.

For every scenario x wording, the neutral and expressive clips come from the
same base rendering, so the comparison is paired. We test whether the delivery
manipulation changed what it was meant to change (pitch variability, pausing)
and did NOT change what it was meant to hold constant (articulation rate,
loudness), and we quantify the side effect on voice clarity (HNR), the main
artifact risk of PSOLA resynthesis.

The wording manipulation is checked the same way on the text features, plus
the content-unit equivalence check from stimuli.py.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

DELIVERY_CHECKS = [
    ("ac_f0_sd_st", "Pitch variability (F0 SD, semitones)", "should increase"),
    ("ac_f0_range_st", "Pitch range (5-95%, semitones)", "should increase"),
    ("ac_pause_total_s", "Total pause time (s)", "should increase"),
    ("ac_pause_mean_s", "Mean pause length (s)", "should increase"),
    ("ac_articulation_rate_syl_s", "Articulation rate (syll/s, pauses excluded)", "should not change"),
    ("ac_intensity_mean_db", "Mean intensity (dB)", "should not change"),
    ("ac_hnr_db", "Harmonics-to-noise ratio (dB)", "artifact check"),
    ("ac_duration_s", "Clip duration (s)", "follows from pauses"),
]
WORDING_CHECKS = [
    ("txt_contractions_per_100w", "Contractions per 100 words", "should increase"),
    ("txt_second_person_per_100w", "Second-person address per 100 words", "should increase"),
    ("txt_flesch_reading_ease", "Flesch reading ease", "should increase"),
    ("txt_n_words", "Words", "should stay similar"),
    ("ac_articulation_rate_syl_s", "Articulation rate (syll/s)", "should stay similar"),
]


def paired(df, col, a_mask, b_mask, keys):
    a = df[a_mask].set_index(keys)[col]
    b = df[b_mask].set_index(keys)[col]
    a, b = a.align(b, join="inner")
    d = b - a
    t = stats.ttest_rel(b, a)
    w = stats.wilcoxon(b, a) if (d != 0).any() else None
    dz = d.mean() / d.std(ddof=1) if d.std(ddof=1) > 0 else np.inf
    return {"n_pairs": int(len(d)), "mean_a": float(a.mean()), "mean_b": float(b.mean()), "mean_diff": float(d.mean()),
            "ci95": [float(d.mean() - 1.96 * d.std(ddof=1) / np.sqrt(len(d))), float(d.mean() + 1.96 * d.std(ddof=1) / np.sqrt(len(d)))],
            "cohens_dz": float(dz), "t": float(t.statistic), "p_t": float(t.pvalue),
            "p_wilcoxon": float(w.pvalue) if w else 1.0}


def run(clips: pd.DataFrame) -> dict:
    main = clips[clips["set"] == "main"]
    out = {"delivery": {}, "wording": {}, "delivery_by_voice": {}}
    for col, label, expect in DELIVERY_CHECKS:
        r = paired(main, col, main.delivery == "neutral", main.delivery == "expressive", ["scenario_id", "wording"])
        out["delivery"][col] = {"label": label, "expectation": expect, **r}
    for col, label, expect in WORDING_CHECKS:
        r = paired(main, col, main.wording == "formal", main.wording == "conversational", ["scenario_id", "delivery"])
        out["wording"][col] = {"label": label, "expectation": expect, **r}
    for v, g in main.groupby("voice"):
        out["delivery_by_voice"][v] = {c: paired(g, c, g.delivery == "neutral", g.delivery == "expressive", ["scenario_id", "wording"])["mean_diff"]
                                       for c in ["ac_f0_sd_st", "ac_hnr_db"]}
    # separation: do the two delivery conditions overlap at all on pitch variability, within voice?
    sep = {}
    for v, g in main.groupby("voice"):
        n_max = g[g.delivery == "neutral"]["ac_f0_sd_st"].max(); e_min = g[g.delivery == "expressive"]["ac_f0_sd_st"].min()
        sep[v] = {"neutral_max": float(n_max), "expressive_min": float(e_min), "overlap": bool(n_max >= e_min)}
    out["f0_separation_by_voice"] = sep
    return out
