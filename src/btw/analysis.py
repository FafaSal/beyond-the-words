"""Analysis of pairwise preference data (works the same on simulated or real trials).

1. Factorial effects  (primary, confirmatory)
   Bradley-Terry-structured logistic model on non-tie trials:
     logit P(first clip chosen) = pos + bW*dW + bD*dD + bWD*dWD + covariates
   where d* = (first - second) contrast codes. bW, bD and bWD are the wording,
   delivery and interaction effects in log-odds. Covariates absorb the two
   confounds found in the manipulation check: voice clarity (HNR) and
   articulation rate differences. Inference uses two-way cluster-robust
   standard errors (participants x scenarios); a variational-Bayes mixed model
   with participant and scenario random slopes is fitted as a robustness check.
2. Effects by context (exploratory).
3. Bradley-Terry scores per clip (for the human-likeness vs preference figure).
4. Preference prediction: text-only, audio-only and multimodal models, grouped
   5-fold cross-validation by scenario, accuracy / log loss / Brier / ECE.
5. Reliability: agreement on the repeat trials.
6. Power analysis by simulation.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from .design import DIFF

warnings.filterwarnings("ignore")

TEXT_FEATS = ["txt_n_words", "txt_flesch_reading_ease", "txt_contractions_per_100w", "txt_second_person_per_100w",
              "txt_first_person_per_100w", "txt_hedges_per_100w", "txt_informal_markers_per_100w",
              "txt_opens_with_acknowledgement", "txt_asks_question", "txt_mean_word_length", "txt_words_per_sentence"]
AUDIO_FEATS = ["ac_duration_s", "ac_speaking_rate_syl_s", "ac_articulation_rate_syl_s", "ac_f0_sd_st", "ac_f0_range_st",
               "ac_pause_total_s", "ac_pause_mean_s", "ac_pauses_per_min", "ac_intensity_sd_db", "ac_hnr_db"]


def prepare(trials: pd.DataFrame, clips: pd.DataFrame) -> pd.DataFrame:
    c = clips.set_index("clip_id")
    df = trials[trials["repeat_of"].isna()].copy()
    sign = np.where(df.target_first, 1, -1)
    d = np.array([DIFF[t] for t in df.type])
    df["dW"], df["dD"], df["dWD"] = d[:, 0] * sign, d[:, 1] * sign, d[:, 2] * sign
    for f in ["ac_hnr_db", "ac_articulation_rate_syl_s"]:
        z = (c[f] - c[f].mean()) / c[f].std()
        df["d_" + f] = z.reindex(df.clip_left).values - z.reindex(df.clip_right).values
    df["y"] = (df.choice == "left").astype(float)
    df["tie"] = df.choice == "none"
    df["chose_target"] = np.where(df.tie, np.nan, (df.choice == "left") == df.target_first).astype(float)
    return df


FIXED = ["pos", "dW", "dD", "dWD"]
COVARIATES = ["d_ac_hnr_db", "d_ac_articulation_rate_syl_s"]


def _design(df, covariates=False):
    cols = FIXED[1:] + (COVARIATES if covariates else [])
    X = df[cols].copy(); X.insert(0, "pos", 1.0)
    return X


def fit_effects(df: pd.DataFrame, covariates: bool = False) -> dict:
    """Primary model: total effects of the manipulations as listeners heard them.
    covariates=True adds the voice-clarity and articulation-rate differences
    (sensitivity analysis; note HNR is strongly collinear with delivery)."""
    d = df[~df.tie]
    X = _design(d, covariates)
    groups = np.column_stack([pd.factorize(d.participant)[0], pd.factorize(d.scenario_id)[0]])
    res = sm.GLM(d.y, X, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": groups})
    ci = res.conf_int()
    est = {k: {"estimate": float(res.params[k]), "se": float(res.bse[k]), "ci95": [float(ci.loc[k, 0]), float(ci.loc[k, 1])],
               "p": float(res.pvalues[k])} for k in X.columns}
    # derived probabilities for the factorial plot
    b = res.params; V = res.cov_params()
    def lin(w):  # probability and delta-method CI of a linear combination
        w = pd.Series(w).reindex(b.index).fillna(0)
        m = float(w @ b); s = float(np.sqrt(w @ V @ w))
        f = lambda z: 1 / (1 + np.exp(-z))
        return {"p": f(m), "ci95": [f(m - 1.96 * s), f(m + 1.96 * s)], "logit": m, "se": s}
    est["cells"] = {
        "expressive_vs_neutral | formal": lin({"dD": 1}),
        "expressive_vs_neutral | conversational": lin({"dD": 1, "dWD": 1}),
        "conversational_vs_formal | neutral": lin({"dW": 1}),
        "conversational_vs_formal | expressive": lin({"dW": 1, "dWD": 1}),
    }
    est["n_trials"] = int(len(d)); est["n_ties"] = int(df.tie.sum())
    return est


def fit_mixed(df: pd.DataFrame) -> dict:
    """Robustness check: random participant and scenario slopes for dW and dD."""
    from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
    d = df[~df.tie].reset_index(drop=True)
    X = _design(d)
    vcs = []
    for g in ["participant", "scenario_id"]:
        for s in ["dW", "dD"]:
            dummies = pd.get_dummies(d[g]).astype(float).mul(d[s], axis=0)
            vcs.append(dummies.values)
    exog_vc = np.hstack(vcs)
    ident = np.concatenate([np.full(v.shape[1], i) for i, v in enumerate(vcs)])
    m = BinomialBayesMixedGLM(d.y.values, X.values, exog_vc, ident, vcp_p=1.0, fe_p=2.0)
    r = m.fit_vb()
    out = {n: {"estimate": float(r.fe_mean[i]), "ci95": [float(r.fe_mean[i] - 1.96 * r.fe_sd[i]), float(r.fe_mean[i] + 1.96 * r.fe_sd[i])]}
           for i, n in enumerate(FIXED)}
    out["random_slope_sd"] = {f"{g}:{s}": float(np.exp(r.vcp_mean[k])) for k, (g, s) in
                              enumerate([(g, s) for g in ["participant", "scenario"] for s in ["dW", "dD"]])}
    return out


def by_context(df: pd.DataFrame) -> dict:
    out = {}
    for ctx, g in df[~df.tie].groupby("context"):
        for fac, types in [("wording", ["wN", "wE"]), ("delivery", ["dF", "dC"])]:
            h = g[g.type.isin(types)]
            p = h.chose_target.mean(); n = len(h)
            se = np.sqrt(p * (1 - p) / n)
            out.setdefault(ctx, {})[fac] = {"p_choose_target": float(p), "ci95": [float(p - 1.96 * se), float(p + 1.96 * se)], "n": int(n)}
    return out


def cell_proportions(df: pd.DataFrame, n_boot=1000, seed=0) -> dict:
    """Raw share choosing the manipulated version, per comparison type, with a
    two-way (participant x scenario) cluster bootstrap."""
    rng = np.random.default_rng(seed)
    d = df[~df.tie]
    P, Sc = d.participant.unique(), d.scenario_id.unique()
    out = {t: {"p": float(d[d.type == t].chose_target.mean())} for t in DIFF}
    boots = {t: [] for t in DIFF}
    by = {(p, s): g for (p, s), g in d.groupby(["participant", "scenario_id"])}
    for _ in range(n_boot):
        bp = rng.choice(P, len(P)); bs = rng.choice(Sc, len(Sc))
        cp = pd.Series(bp).value_counts(); cs = pd.Series(bs).value_counts()
        w = d.participant.map(cp).fillna(0) * d.scenario_id.map(cs).fillna(0)
        for t in DIFF:
            m = d.type == t
            boots[t].append(float(np.average(d.chose_target[m], weights=w[m])) if w[m].sum() else np.nan)
    for t in DIFF:
        out[t]["ci95"] = [float(np.nanpercentile(boots[t], 2.5)), float(np.nanpercentile(boots[t], 97.5))]
    return out


def bt_scores(df: pd.DataFrame, clips: pd.DataFrame, C=1.0) -> pd.Series:
    d = df[~df.tie]
    ids = sorted(set(d.clip_left) | set(d.clip_right))
    idx = {c: i for i, c in enumerate(ids)}
    X = np.zeros((len(d), len(ids)))
    X[np.arange(len(d)), d.clip_left.map(idx)] = 1
    X[np.arange(len(d)), d.clip_right.map(idx)] = -1
    m = LogisticRegression(C=C, fit_intercept=True, max_iter=2000).fit(X, d.y)
    s = pd.Series(m.coef_[0], index=ids)
    # scores are identified only within scenario (clips are compared within scenario): centre per scenario
    return s - s.groupby(s.index.str[:5]).transform("mean")


def mean_ratings(trials: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for side in ("left", "right"):
        r = trials.dropna(subset=["rating"])[["rating", f"clip_{side}", f"rating_{side}"]]
        r.columns = ["dimension", "clip_id", "value"]
        rows.append(r)
    return pd.concat(rows).groupby(["clip_id", "dimension"]).value.mean().unstack()


def _ece(p, y, bins=10):
    e = 0.0
    for lo in np.linspace(0, 1, bins + 1)[:-1]:
        m = (p >= lo) & (p < lo + 1 / bins)
        if m.any():
            e += m.mean() * abs(p[m].mean() - y[m].mean())
    return float(e)


def predict_models(df: pd.DataFrame, clips: pd.DataFrame, n_boot=1000, seed=0) -> dict:
    """Pairwise preference prediction from clip features (feature-difference
    Bradley-Terry). Ratings are never used as inputs."""
    d = df[~df.tie].reset_index(drop=True)
    c = clips.set_index("clip_id")
    feats = {"text_only": TEXT_FEATS, "audio_only": AUDIO_FEATS, "multimodal": TEXT_FEATS + AUDIO_FEATS}
    z = (c[TEXT_FEATS + AUDIO_FEATS] - c[TEXT_FEATS + AUDIO_FEATS].mean()) / c[TEXT_FEATS + AUDIO_FEATS].std().replace(0, 1)
    out, preds = {}, {}
    gkf = GroupKFold(n_splits=5)
    groups = d.scenario_id.values
    for name, cols in feats.items():
        X = (z.loc[d.clip_left, cols].values - z.loc[d.clip_right, cols].values)
        p = np.zeros(len(d))
        for tr, te in gkf.split(X, d.y, groups):
            m = LogisticRegression(C=0.5, max_iter=2000).fit(X[tr], d.y[tr])
            p[te] = m.predict_proba(X[te])[:, 1]
        preds[name] = p
    preds["position_only"] = np.full(len(d), d.y.mean())
    y = d.y.values
    rng = np.random.default_rng(seed)
    scen = d.scenario_id.unique()
    members = {s: np.where(d.scenario_id.values == s)[0] for s in scen}
    for name, p in preds.items():
        acc = ((p > 0.5) == y).mean()
        ll = -np.mean(y * np.log(np.clip(p, 1e-6, 1)) + (1 - y) * np.log(np.clip(1 - p, 1e-6, 1)))
        boot = []
        for _ in range(n_boot):
            idx = np.concatenate([members[s] for s in rng.choice(scen, len(scen))])
            boot.append(((p[idx] > 0.5) == y[idx]).mean())
        out[name] = {"accuracy": float(acc), "accuracy_ci95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                     "log_loss": float(ll), "brier": float(np.mean((p - y) ** 2)), "ece": _ece(p, y),
                     "accuracy_by_type": {t: float(((p[d.type == t] > 0.5) == y[d.type == t]).mean()) for t in DIFF},
                     "calibration": [[float(p[(p >= lo) & (p < lo + .1)].mean()), float(y[(p >= lo) & (p < lo + .1)].mean()),
                                      int(((p >= lo) & (p < lo + .1)).sum())] for lo in np.linspace(0, .9, 10) if ((p >= lo) & (p < lo + .1)).sum() >= 5]}
    # standardized coefficients of the multimodal model fitted on all data
    X = (z.loc[d.clip_left, feats["multimodal"]].values - z.loc[d.clip_right, feats["multimodal"]].values)
    m = LogisticRegression(C=0.5, max_iter=2000).fit(X, y)
    out["multimodal_coefficients"] = dict(zip(feats["multimodal"], map(float, m.coef_[0])))
    return out


def reliability(trials: pd.DataFrame) -> dict:
    rep = trials[trials.repeat_of.notna()]
    orig = trials[trials.repeat_of.isna()].set_index(["participant", "trial"])
    same = []
    for _, r in rep.iterrows():
        o = orig.loc[(r.participant, int(r.repeat_of))]
        pick = lambda row: "none" if row.choice == "none" else (row[f"clip_{row.choice}"])
        same.append(pick(o) == pick(r))
    return {"n_repeat_pairs": len(same), "agreement": float(np.mean(same)) if same else None}


def power(plans_fn, clips, truth_fn, n_list=(12, 24, 36, 48, 72), effect_grid=None, reps=150, seed=0):
    """Share of simulated studies whose 95% CI excludes zero, per effect."""
    from .simulate import simulate
    out = []
    rng = np.random.default_rng(seed)
    for label, truth in (effect_grid or {}).items():
        for n in n_list:
            plans = plans_fn(n)
            hits = {"dW": 0, "dD": 0, "dWD": 0}
            for r in range(reps):
                tr = simulate(plans, clips, truth, seed=int(rng.integers(1e9)))
                est = fit_effects(prepare(tr, clips))
                for k in hits:
                    hits[k] += est[k]["ci95"][0] > 0
            out.append({"scenario": label, "n_participants": n, "judgments_per_comparison": n * 24 // 144,
                        **{f"power_{k}": v / reps for k, v in hits.items()}})
            print(label, n, {k: round(v / reps, 2) for k, v in hits.items()}, flush=True)
    return out
