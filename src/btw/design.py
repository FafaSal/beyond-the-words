"""Comparison set and balanced allocation of trials to participants.

Four comparisons per scenario, each isolating one factor:
  dF  A vs B  delivery, wording held formal          target = B (expressive)
  dC  C vs D  delivery, wording held conversational  target = D
  wN  A vs C  wording, delivery held neutral         target = C (conversational)
  wE  B vs D  wording, delivery held expressive      target = D
36 scenarios x 4 = 144 comparisons.

Allocation for 36 participants x 24 trials (+2 repeat trials):
  participant p sees scenario s iff (s - p) mod 36 < 24
  comparison type t = (s + p) mod 4
This gives every comparison exactly 6 independent judgments, every
participant exactly 6 trials of each type, and no participant ever hears the
same scenario twice (except in the 2 repeat trials used for test-retest
reliability). Presentation order (target first or second) is balanced within
participant and type; trial order is shuffled with a recorded seed.

Each trial asks the overall preference, then ONE secondary rating dimension
(rotated) for both clips; an open-ended explanation is asked on every 4th trial.
"""
from __future__ import annotations

import json
import random

COMPARISONS = {"dF": ("A", "B", "B"), "dC": ("C", "D", "D"), "wN": ("A", "C", "C"), "wE": ("B", "D", "D")}
TYPES = ["dF", "dC", "wN", "wE"]
# contrast coding of (target - other) on wording W, delivery D and interaction WD
DIFF = {"dF": (0, 1, 0), "dC": (0, 1, 1), "wN": (1, 0, 0), "wE": (1, 0, 1)}
RATINGS = ["naturalness", "appropriateness", "warmth", "helpfulness", "humanlike"]
RATING_TEXT = {
    "naturalness": "How natural did the voice delivery sound?",
    "appropriateness": "How well did the response fit the situation?",
    "warmth": "How warm did the response feel?",
    "helpfulness": "How useful was the response?",
    "humanlike": "How much did it sound like human speech?",
}


def comparisons(scenario_ids):
    out = []
    for s in scenario_ids:
        for t in TYPES:
            a, b, tgt = COMPARISONS[t]
            out.append({"comparison_id": f"{s}_{t}", "scenario_id": s, "type": t,
                        "clip_x": f"{s}_{a}", "clip_y": f"{s}_{b}", "target": f"{s}_{tgt}"})
    return out


def allocate(scenario_ids, n_participants=36, per_participant=24, n_repeats=2, seed=2026):
    S = len(scenario_ids)
    plans = []
    for p in range(n_participants):
        rng = random.Random(seed * 1000 + p)
        q = p % S  # designs beyond 36 participants repeat the cyclic pattern with fresh randomisation
        trials = []
        for s_idx in range(S):
            if (s_idx - q) % S < per_participant:
                t = TYPES[(s_idx + q) % 4]
                trials.append({"scenario_id": scenario_ids[s_idx], "type": t})
        # balance target position within each type
        for t in TYPES:
            idx = [i for i, tr in enumerate(trials) if tr["type"] == t]
            flags = [True, False] * (len(idx) // 2) + [True] * (len(idx) % 2)
            rng.shuffle(flags)
            for i, f in zip(idx, flags):
                trials[i]["target_first"] = f
        rng.shuffle(trials)
        for i, tr in enumerate(trials):
            a, b, tgt = COMPARISONS[tr["type"]]
            other = a if tgt == b else b
            first, second = (tgt, other) if tr["target_first"] else (other, tgt)
            tr.update(trial=i + 1, comparison_id=f"{tr['scenario_id']}_{tr['type']}",
                      clip_left=f"{tr['scenario_id']}_{first}", clip_right=f"{tr['scenario_id']}_{second}",
                      target=f"{tr['scenario_id']}_{tgt}", rating=RATINGS[(i + p) % len(RATINGS)],
                      ask_why=(i % 4 == 3), repeat_of=None)
        # repeat trials: two earlier trials again, sides swapped, at the end
        for k, src in enumerate(rng.sample(trials[: per_participant // 2], n_repeats)):
            rep = dict(src, trial=per_participant + k + 1, clip_left=src["clip_right"], clip_right=src["clip_left"],
                       target_first=not src["target_first"], ask_why=False, rating=None, repeat_of=src["trial"])
            trials.append(rep)
        plans.append({"participant": f"P{p + 1:02d}", "seed": seed * 1000 + p, "trials": trials})
    return plans


def check_balance(plans):
    from collections import Counter
    comp = Counter(t["comparison_id"] for pl in plans for t in pl["trials"] if t["repeat_of"] is None)
    per_type = [Counter(t["type"] for t in pl["trials"] if t["repeat_of"] is None) for pl in plans]
    same_scen = max(Counter(t["scenario_id"] for t in pl["trials"] if t["repeat_of"] is None).most_common(1)[0][1] for pl in plans)
    first = Counter(t["target_first"] for pl in plans for t in pl["trials"] if t["repeat_of"] is None)
    return {"judgments_per_comparison": sorted(set(comp.values())), "n_comparisons": len(comp),
            "trials_per_type_per_participant": sorted({v for c in per_type for v in c.values()}),
            "max_trials_same_scenario": same_scen, "target_first_split": dict(first)}


def save(plans, path):
    path.write_text(json.dumps(plans, separators=(",", ":")))
