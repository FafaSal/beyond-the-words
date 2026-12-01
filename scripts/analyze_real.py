"""Analyse real listening-study data exported by site/study (JSON or CSV files).

    python scripts/analyze_real.py data/real/*.json
Writes results/real_analysis.json. Trials are excluded only if the participant
did not listen to both clips to the end. Headphone-check results are kept as a
covariate, not an exclusion rule (see docs/research_design.md).
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from btw import analysis as A  # noqa: E402
from run_all import dump  # noqa: E402


def load(paths):
    frames = []
    for p in map(Path, paths):
        if p.suffix == ".json":
            r = json.loads(p.read_text())
            t = pd.DataFrame(r["trials"]); t["headphone_pass"] = r.get("headphone", {}).get("passed")
        else:
            t = pd.read_csv(p)
        frames.append(t)
    df = pd.concat(frames, ignore_index=True)
    df["repeat_of"] = pd.to_numeric(df["repeat_of"], errors="coerce")
    df["target_first"] = df["target_first"].astype(str).str.lower().isin(["true", "1"])
    return df


def main(paths):
    clips = pd.read_csv(ROOT / "data" / "clips.csv")
    raw = load(paths)
    main_t = raw[raw.type.isin(["dF", "dC", "wN", "wE"])]
    kept = main_t[main_t.listened_full.astype(str).str.lower().isin(["true", "1"])]
    df = A.prepare(kept, clips)
    out = {"SIMULATED": False, "n_participants": int(kept.participant.nunique()), "n_trials": int(len(kept)),
           "excluded_not_listened": int(len(main_t) - len(kept)), "effects": A.fit_effects(df),
           "effects_adjusted": A.fit_effects(df, covariates=True), "by_context": A.by_context(df),
           "reliability": A.reliability(kept)}
    if kept.participant.nunique() >= 10:
        out["effects_mixed"] = A.fit_mixed(df)
        out["cell_proportions"] = A.cell_proportions(df)
        out["models"] = A.predict_models(df, clips)
    dump(out, ROOT / "results" / "real_analysis.json")
    print(json.dumps({k: out["effects"][k]["estimate"] for k in ["dW", "dD", "dWD"]}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
