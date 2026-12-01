import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from btw import analysis as A  # noqa: E402
from btw.design import DIFF, allocate, check_balance  # noqa: E402
from btw.simulate import Truth, implied_total_effects, simulate  # noqa: E402
from btw.stimuli import AGREEMENT_SET, SCENARIOS, check_content_equivalence, text_features  # noqa: E402

CLIPS = pd.read_csv(ROOT / "data" / "clips.csv")
IDS = [s["id"] for s in SCENARIOS]


def test_scenario_library():
    assert len(SCENARIOS) == 36 and len(AGREEMENT_SET) == 8
    assert {s["context"] for s in SCENARIOS} == {"information", "planning", "troubleshooting", "uncertainty", "emotional", "disagreement"}


def test_content_equivalence():
    for s in SCENARIOS:
        for unit, ok in check_content_equivalence(s).items():
            assert all(ok.values()), (s["id"], unit)


def test_wording_differs_as_designed():
    f = pd.DataFrame([text_features(s["formal"]) for s in SCENARIOS])
    c = pd.DataFrame([text_features(s["conversational"]) for s in SCENARIOS])
    informal = ["contractions_per_100w", "second_person_per_100w", "informal_markers_per_100w", "first_person_per_100w"]
    assert (c[informal].sum(axis=1) > f[informal].sum(axis=1)).all()  # every conversational version is more informal
    assert c.flesch_reading_ease.mean() > f.flesch_reading_ease.mean() + 15
    assert 0.85 < (c.n_words / f.n_words).mean() < 1.2


def test_clip_table_complete():
    main = CLIPS[CLIPS.set == "main"]
    assert len(main) == 144 and len(CLIPS) == 160
    assert main.groupby("scenario_id").condition.nunique().eq(4).all()
    assert main.groupby("scenario_id").voice.nunique().eq(1).all()  # one voice within a scenario


def test_delivery_manipulation_separates_conditions():
    main = CLIPS[CLIPS.set == "main"]
    for _, g in main.groupby("voice"):
        assert g[g.delivery == "neutral"].ac_f0_sd_st.max() < g[g.delivery == "expressive"].ac_f0_sd_st.min()
    piv = main.pivot_table(index=["scenario_id", "wording"], columns="delivery", values="ac_articulation_rate_syl_s")
    assert (piv.expressive - piv.neutral).abs().mean() < 0.05


def test_design_balance():
    b = check_balance(allocate(IDS))
    assert b["judgments_per_comparison"] == [6] and b["n_comparisons"] == 144
    assert b["trials_per_type_per_participant"] == [6] and b["max_trials_same_scenario"] == 1
    assert b["target_first_split"][True] == b["target_first_split"][False]


def test_simulation_is_labelled_and_analysis_runs():
    tr = simulate(allocate(IDS), CLIPS, Truth(), seed=5)
    assert tr.simulated.all()
    est = A.fit_effects(A.prepare(tr, CLIPS))
    for k in ["dW", "dD", "dWD"]:
        assert np.isfinite(est[k]["estimate"]) and est[k]["ci95"][0] < est[k]["ci95"][1]


def test_contrast_codes():
    assert DIFF["dF"] == (0, 1, 0) and DIFF["dC"] == (0, 1, 1) and DIFF["wN"] == (1, 0, 0) and DIFF["wE"] == (1, 0, 1)


def test_null_simulation_not_biased():
    null = Truth(bW=0, bD=0, bWD=0, bHNR=0, ctxW={}, pos_bias=0)
    est = [A.fit_effects(A.prepare(simulate(allocate(IDS), CLIPS, null, seed=s), CLIPS))["dD"]["estimate"] for s in range(20)]
    assert abs(np.mean(est)) < 0.1


def test_implied_effects_include_clarity_penalty():
    imp = implied_total_effects(CLIPS, Truth())
    assert imp["dD"] < Truth().bD  # expressive clips lose clarity, so the total effect is smaller than the designed one


def test_site_data_present():
    lab = json.loads((ROOT / "site" / "data" / "lab.json").read_text())
    assert len(lab["clips"]) == 160 and "manipulation" in lab
    design = json.loads((ROOT / "site" / "study" / "design.json").read_text())
    assert len(design["main"]) == 36 and len(design["agreement"]) == 36
