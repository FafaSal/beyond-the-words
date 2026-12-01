"""Assemble site/ for GitHub Pages: the Conversation Lab (site/index.html),
the listening study (site/study/), audio and compact data files.

    python scripts/build_site.py
"""
from __future__ import annotations

import json
import random
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from btw.design import allocate  # noqa: E402
from btw.stimuli import AGREEMENT_SET, CONTEXTS, SCENARIOS  # noqa: E402

SITE = ROOT / "site"


def agreement_plans(n=36, seed=77):
    plans = []
    for p in range(n):
        rng = random.Random(seed * 100 + p)
        items = [a[0] for a in AGREEMENT_SET]; rng.shuffle(items)
        firsts = [True, False] * 4; rng.shuffle(firsts)
        trials = []
        for i, (aid, cf) in enumerate(zip(items, firsts)):
            c, v = f"{aid}_C", f"{aid}_V"
            trials.append({"trial": i + 1, "scenario_id": aid, "type": "agr", "comparison_id": f"{aid}_agr",
                           "clip_left": c if cf else v, "clip_right": v if cf else c, "target": c,
                           "rating": ["accuracy", "warmth", "honesty", "appropriateness"][(i + p) % 4], "ask_why": i % 3 == 2, "repeat_of": None})
        plans.append({"participant": f"A{p + 1:02d}", "seed": seed * 100 + p, "trials": trials,
                      "practice": None})
    return plans


def main():
    clips = pd.read_csv(ROOT / "data" / "clips.csv")
    (SITE / "audio").mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "stimuli" / "mp3").glob("*.mp3"):
        shutil.copy2(f, SITE / "audio" / f.name)
    shutil.copytree(ROOT / "data" / "viz", SITE / "data" / "viz", dirs_exist_ok=True)

    # study files
    ids = [s["id"] for s in SCENARIOS]
    plans = allocate(ids)
    for pl in plans:  # practice: a scenario this participant never meets
        seen = {t["scenario_id"] for t in pl["trials"]}
        s = next(x for x in ids if x not in seen)
        pl["practice"] = {"trial": 0, "scenario_id": s, "type": "wN", "comparison_id": f"{s}_wN", "clip_left": f"{s}_A",
                          "clip_right": f"{s}_C", "target": f"{s}_C", "rating": None, "ask_why": False, "repeat_of": None}
    ap = agreement_plans()
    for pl in ap:
        pl["practice"] = plans[0]["practice"]
    (SITE / "study" / "design.json").write_text(json.dumps({"main": plans, "agreement": ap}, separators=(",", ":")))
    cmap = {r.clip_id: {"user": r.user, "context": r.context} for r in clips.itertuples()}
    (SITE / "study" / "clips.json").write_text(json.dumps(cmap, separators=(",", ":")))

    # lab data
    res = lambda n: json.loads((ROOT / "results" / n).read_text())
    sim = res("simulated_analysis.json")
    keep = ["clip_id", "set", "scenario_id", "context", "condition", "wording", "delivery", "voice", "user", "text",
            "ac_duration_s", "ac_f0_sd_st", "ac_f0_range_st", "ac_pause_total_s", "ac_pause_mean_s", "ac_articulation_rate_syl_s",
            "ac_hnr_db", "ac_intensity_mean_db", "txt_n_words", "txt_flesch_reading_ease", "txt_contractions_per_100w",
            "txt_second_person_per_100w"]
    lab = {
        "contexts": CONTEXTS,
        "clips": clips[keep].round(3).to_dict(orient="records"),
        "manipulation": res("manipulation_check.json"),
        "balance": res("design_balance.json"),
        "power": res("power.json"),
        "recovery": {k: v for k, v in res("parameter_recovery.json").items() if k != "estimates"},
        "recovery_estimates": res("parameter_recovery.json")["estimates"],
        "simulated": {"implied": sim["implied_total_effects"], "cells": sim["effects"]["cells"],
                      "effects": {k: sim["effects"][k] for k in ["dW", "dD", "dWD"]},
                      "models": {k: {kk: v[kk] for kk in ["accuracy", "accuracy_ci95", "log_loss", "brier", "ece", "calibration"]}
                                 for k, v in sim["models"].items() if k != "multimodal_coefficients"},
                      "humanlike_r": sim["humanlike_vs_preference_r"],
                      "clip_scores": sim["clip_scores"], "reliability": sim["reliability"]},
    }
    (SITE / "data" / "lab.json").write_text(json.dumps(lab, separators=(",", ":")))
    print("site built:", sum(1 for _ in (SITE / "audio").glob("*.mp3")), "clips")


if __name__ == "__main__":
    main()
