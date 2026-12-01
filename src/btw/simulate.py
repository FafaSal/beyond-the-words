"""SIMULATED LISTENERS: for pipeline validation and power analysis only.

No human has rated these clips yet. This module generates synthetic trial data
from a generative model with KNOWN, ASSUMED parameters, so that we can:

  1. run the full analysis end to end before collecting data,
  2. check that the analysis recovers the parameters it was given
     (parameter recovery), and
  3. estimate statistical power for different sample sizes.

Nothing produced from this module is a finding about people. Every output file
carries simulated=True and every figure made from it is stamped SIMULATED.

Generative model (per trial, participant p, comparison target T vs other O):
  utility(c) = bW*W + bD*D + bWD*W*D + ctxW[context]*W + bHNR*z(HNR_c) + item_c
  logit P(first clip chosen) = sign * (dU + uD_p*dD + uW_p*dW) + pos_p
  where sign = +1 if the target was played first, item_c ~ N(0, item_sd),
  participant slopes uD_p, uW_p ~ N(0, slope_sd), pos_p ~ N(pos_bias, 0.1).
  "No meaningful preference" is chosen with probability tie_rate * exp(-|logit|).
Secondary ratings are generated from clip properties plus participant and
residual noise (see RATING_MODEL), so that human-likeness and preference are
related but not identical.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd

from .design import DIFF


@dataclass
class Truth:
    bW: float = 0.45          # conversational wording, log-odds
    bD: float = 0.30          # expressive delivery, log-odds
    bWD: float = 0.15         # interaction
    bHNR: float = 0.15        # per SD of voice clarity
    ctxW: dict = field(default_factory=lambda: {"emotional": 0.35, "disagreement": 0.15, "uncertainty": 0.05,
                                                "planning": 0.0, "troubleshooting": -0.10, "information": -0.25})
    item_sd: float = 0.25
    slope_sd: float = 0.40
    pos_bias: float = 0.10
    tie_rate: float = 0.20


def _z(s):
    return (s - s.mean()) / s.std()


def simulate(plans, clips: pd.DataFrame, truth: Truth = Truth(), seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    c = clips[clips["set"] == "main"].set_index("clip_id").copy()
    W = (c.wording == "conversational").astype(float); D = (c.delivery == "expressive").astype(float)
    hnr = _z(c.ac_hnr_db)
    item = pd.Series(rng.normal(0, truth.item_sd, len(c)), index=c.index)
    util = truth.bW * W + truth.bD * D + truth.bWD * W * D + c.context.map(truth.ctxW).fillna(0) * W + truth.bHNR * hnr + item
    # latent clip-level rating means (1-7 scale), RATING_MODEL
    f0z, pz = _z(c.ac_f0_sd_st), _z(c.ac_pause_mean_s)
    latent = {
        "humanlike": 3.6 + 0.70 * f0z + 0.35 * pz + 0.25 * hnr + 0.20 * W,
        "naturalness": 3.8 + 0.45 * f0z + 0.20 * pz + 0.45 * hnr + 0.35 * W,
        "warmth": 3.6 + 0.90 * W + 0.45 * D,
        "appropriateness": 4.0 + 0.50 * W + 0.25 * D + 0.35 * W * (c.context == "emotional"),
        "helpfulness": 4.8 + 0.10 * W + 0.05 * D,
    }
    rows = []
    for pl in plans:
        uD, uW = rng.normal(0, truth.slope_sd, 2)
        pos = rng.normal(truth.pos_bias, 0.1)
        r_off = rng.normal(0, 0.5)
        for t in pl["trials"]:
            tgt = t["target"]; other = t["clip_right"] if t["clip_left"] == tgt else t["clip_left"]
            dW, dD, dWD = DIFF[t["type"]]
            dU = util[tgt] - util[other] + uD * dD + uW * dW
            sign = 1 if t["clip_left"] == tgt else -1
            logit = sign * dU + pos
            if rng.random() < truth.tie_rate * np.exp(-abs(logit)):
                choice = "none"
            else:
                choice = "left" if rng.random() < 1 / (1 + np.exp(-logit)) else "right"
            row = dict(participant=pl["participant"], trial=t["trial"], scenario_id=t["scenario_id"],
                       context=c.loc[tgt, "context"], type=t["type"], comparison_id=t["comparison_id"],
                       clip_left=t["clip_left"], clip_right=t["clip_right"], target=tgt,
                       target_first=t["clip_left"] == tgt, choice=choice, repeat_of=t["repeat_of"],
                       rating=t["rating"], rt_ms=float(rng.lognormal(np.log(3500), 0.45)),
                       replays=int(rng.poisson(0.3)), listened_full=True, simulated=True)
            if t["rating"]:
                for side in ("left", "right"):
                    m = latent[t["rating"]][row[f"clip_{side}"]] + r_off
                    row[f"rating_{side}"] = int(np.clip(np.round(m + rng.normal(0, 0.9)), 1, 7))
            rows.append(row)
    df = pd.DataFrame(rows)
    df.attrs["truth"] = asdict(truth)
    return df


def implied_total_effects(clips: pd.DataFrame, truth: Truth = Truth()) -> dict:
    """The log-odds the primary (unadjusted) model should recover under `truth`:
    the designed effects plus the average voice-clarity penalty that comes with
    the expressive resynthesis, and the average context modulation of wording."""
    c = clips[clips["set"] == "main"]
    z = (c.ac_hnr_db - c.ac_hnr_db.mean()) / c.ac_hnr_db.std()
    key = ["scenario_id", "wording"]
    dz_delivery = c.assign(z=z).pivot_table(index=key, columns="delivery", values="z").pipe(
        lambda t: (t.expressive - t.neutral).mean())
    dz_wording = c.assign(z=z).pivot_table(index=["scenario_id", "delivery"], columns="wording", values="z").pipe(
        lambda t: (t.conversational - t.formal).mean())
    ctx = c.drop_duplicates("scenario_id").context.map(truth.ctxW).fillna(0).mean()
    return {"dW": truth.bW + ctx + truth.bHNR * dz_wording, "dD": truth.bD + truth.bHNR * dz_delivery, "dWD": truth.bWD}
