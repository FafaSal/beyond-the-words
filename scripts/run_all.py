"""Pipeline after stimulus generation: manipulation check, study design,
simulated-listener pipeline test, parameter recovery, power, figures, site data.

    python scripts/make_stimuli.py      # once (needs RHVoice + ffmpeg)
    python scripts/run_all.py           # ~6 min; --skip-power reuses results/power.json
    python scripts/build_site.py        # copies audio + data into site/

When real data exists:
    python scripts/analyze_real.py data/real/*.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from btw import analysis as A, figures as F  # noqa: E402
from btw.design import allocate, check_balance, save  # noqa: E402
from btw.manipulation import run as manipulation_check  # noqa: E402
from btw.simulate import Truth, implied_total_effects, simulate  # noqa: E402
from btw.stimuli import SCENARIOS, check_content_equivalence  # noqa: E402

RES, DATA, FIG = ROOT / "results", ROOT / "data", ROOT / "results" / "figures"


def clean(o):
    if isinstance(o, float) and o != o:
        return None
    if isinstance(o, (np.floating,)):
        return clean(float(o))
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    return o


def dump(obj, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(clean(obj), indent=1, allow_nan=False))


def main(skip_power=False):
    clips = pd.read_csv(DATA / "clips.csv")
    ids = [s["id"] for s in SCENARIOS]
    RES.mkdir(exist_ok=True); FIG.mkdir(parents=True, exist_ok=True)

    # 1. real: stimulus checks
    content = {s["id"]: check_content_equivalence(s) for s in SCENARIOS}
    man = manipulation_check(clips)
    man["content_equivalence_failures"] = [(sid, u) for sid, d in content.items() for u, v in d.items() if not all(v.values())]
    dump(man, RES / "manipulation_check.json")
    print("manipulation check done")

    # 2. design
    plans = allocate(ids)
    save(plans, DATA / "design_main.json")
    dump(check_balance(plans), RES / "design_balance.json")

    # 3. SIMULATED listeners: one full study through the whole analysis
    truth = Truth()
    implied = implied_total_effects(clips, truth)
    sim = simulate(plans, clips, truth, seed=1)
    (DATA / "simulated").mkdir(exist_ok=True)
    sim.to_csv(DATA / "simulated" / "trials_SIMULATED.csv", index=False)
    df = A.prepare(sim, clips)
    bt = A.bt_scores(df, clips); ratings = A.mean_ratings(sim)
    sim_res = {"SIMULATED": True, "truth": truth.__dict__, "implied_total_effects": implied,
               "effects": A.fit_effects(df), "effects_adjusted": A.fit_effects(df, covariates=True),
               "effects_mixed": A.fit_mixed(df), "by_context": A.by_context(df), "cell_proportions": A.cell_proportions(df),
               "models": A.predict_models(df, clips), "reliability": A.reliability(sim),
               "humanlike_vs_preference_r": float(pd.DataFrame({"bt": bt, "hl": ratings["humanlike"]}).dropna().corr().iloc[0, 1]),
               "clip_scores": {k: {"bt": float(bt.get(k, np.nan)), **{d: float(ratings.loc[k, d]) if k in ratings.index and pd.notna(ratings.loc[k, d]) else None for d in ratings.columns}}
                               for k in clips[clips.set == "main"].clip_id}}
    dump(sim_res, RES / "simulated_analysis.json")
    print("simulated analysis done")

    # 4. parameter recovery (200 simulated studies)
    est = {k: [] for k in ["dW", "dD", "dWD"]}; cov = {k: 0 for k in est}
    for r in range(200):
        e = A.fit_effects(A.prepare(simulate(plans, clips, truth, seed=1000 + r), clips))
        for k in est:
            est[k].append(e[k]["estimate"]); cov[k] += e[k]["ci95"][0] <= implied[k] <= e[k]["ci95"][1]
    rec = {"SIMULATED": True, "n_sims": 200, "truth": implied, "estimates": est,
           "mean": {k: float(np.mean(v)) for k, v in est.items()}, "sd": {k: float(np.std(v)) for k, v in est.items()},
           "coverage": {k: v / 200 for k, v in cov.items()}}
    dump(rec, RES / "parameter_recovery.json")
    print("recovery", {k: round(rec["mean"][k], 3) for k in est}, rec["coverage"])

    # 5. power
    pw_path = RES / "power.json"
    if not (skip_power and pw_path.exists()):
        half = Truth(bW=truth.bW / 2, bD=truth.bD / 2, bWD=truth.bWD / 2, ctxW={k: v / 2 for k, v in truth.ctxW.items()})
        pw = A.power(lambda n: allocate(ids, n_participants=n), clips, None, n_list=(12, 24, 36, 48, 72, 96, 144),
                     effect_grid={"assumed effects": truth, "half-size effects": half}, reps=150)
        dump(pw, pw_path)
    pw = json.loads(pw_path.read_text())

    # 6. figures
    F.anatomy(DATA / "viz", "EMO01_C", "EMO01_D", FIG / "fig1_anatomy_EMO01.png")
    F.manipulation(clips, FIG / "fig2_manipulation_check.png")
    F.stimulus_space(clips, FIG / "fig3_stimulus_space.png")
    F.factorial(sim_res, implied, FIG / "fig4_SIMULATED_factorial_effects.png")
    F.recovery(rec, FIG / "fig5_SIMULATED_parameter_recovery.png")
    F.power(pw, FIG / "fig6_power_analysis.png")
    F.humanlike_vs_pref(bt, ratings, clips, FIG / "fig7_SIMULATED_humanlike_vs_preference.png")
    F.models(sim_res["models"], FIG / "fig8_SIMULATED_model_comparison.png")
    print("figures done")


if __name__ == "__main__":
    main(skip_power="--skip-power" in sys.argv)
