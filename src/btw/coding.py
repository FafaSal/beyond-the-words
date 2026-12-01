"""Qualitative coding of listeners' explanations ("What influenced your choice?").

Codes (multi-label; see docs/codebook.md):
  WORD  conversational wording        EMO  emotional appropriateness
  VOX   vocal delivery                INFO informational content
  TIME  timing and pacing             ART  distracting artifacts
  OTH   other or unclear

    python -m btw.coding sheet data/real/*.json   -> data/coding/coding_sheet.csv (blinded to condition)
    python -m btw.coding kappa filled.csv          -> per-code Cohen's kappa between coder_1 and coder_2
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score

CODES = ["WORD", "EMO", "VOX", "INFO", "TIME", "ART", "OTH"]


def make_sheet(paths, out=Path("data/coding/coding_sheet.csv"), seed=3):
    rows = []
    for p in paths:
        r = json.loads(Path(p).read_text())
        for t in r["trials"]:
            if t.get("why"):
                rows.append({"item_id": f"{t['participant']}_{t['trial']}", "user_message_context": t.get("context"), "explanation": t["why"]})
    random.Random(seed).shuffle(rows)  # coders never see which comparison or condition the comment came from
    df = pd.DataFrame(rows)
    for c in CODES:
        df[f"coder_1_{c}"] = ""; df[f"coder_2_{c}"] = ""
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    return out


def kappa(path):
    df = pd.read_csv(path)
    out = {}
    for c in CODES:
        a, b = df[f"coder_1_{c}"].fillna(0).astype(int), df[f"coder_2_{c}"].fillna(0).astype(int)
        out[c] = {"kappa": float(cohen_kappa_score(a, b)) if (a.nunique() > 1 or b.nunique() > 1) else None,
                  "prevalence_coder_1": float(a.mean()), "agreement": float((a == b).mean())}
    return out


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    print(make_sheet(args) if cmd == "sheet" else json.dumps(kappa(args[0]), indent=1))
