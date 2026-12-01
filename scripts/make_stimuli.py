"""Generate the full stimulus library, measure it, and run the manipulation check.

    python scripts/make_stimuli.py         (needs: apt-get install rhvoice rhvoice-english ffmpeg)

Outputs
  stimuli/wav/        16-bit WAV masters (not committed; regenerable)
  stimuli/mp3/        48 kbps MP3s used by the study and the Lab
  data/clips.csv      one row per clip: ids, condition, voice, transcript, text + acoustic features
  data/clips_meta.json  generation settings and exact phrase timings per clip
  data/viz/<clip>.json  envelope, pitch contour, phrase and word timings for the web figures
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from btw import acoustics, synth  # noqa: E402
from btw.stimuli import AGREEMENT_SET, SCENARIOS, text_features  # noqa: E402

VOICE_ORDER = ["slt", "bdl", "clb", "alan"]
CONDITIONS = {"A": ("formal", "neutral"), "B": ("formal", "expressive"),
              "C": ("conversational", "neutral"), "D": ("conversational", "expressive")}
CTX_ORDER = ["information", "planning", "troubleshooting", "uncertainty", "emotional", "disagreement"]


def assign_voices():
    """Each voice gets 9 scenarios, spread across contexts (cyclic Latin assignment)."""
    out = {}
    for ci, ctx in enumerate(CTX_ORDER):
        ids = [s["id"] for s in SCENARIOS if s["context"] == ctx]
        for j, sid in enumerate(ids):
            out[sid] = VOICE_ORDER[(j + ci) % 4]
    return out


def jobs():
    vmap = assign_voices()
    for s in SCENARIOS:
        for cond, (reg, deliv) in CONDITIONS.items():
            yield dict(clip_id=f"{s['id']}_{cond}", set="main", scenario_id=s["id"], context=s["context"], condition=cond,
                       wording=reg, delivery=deliv, voice=vmap[s["id"]], user=s["user"], text=s[reg])
    for i, (aid, user, correction, validation) in enumerate(AGREEMENT_SET):
        for ver, text in [("correction", correction), ("validation", validation)]:
            yield dict(clip_id=f"{aid}_{ver[0].upper()}", set="agreement", scenario_id=aid, context="agreement",
                       condition=ver, wording="conversational", delivery="expressive", voice=VOICE_ORDER[i % 4],
                       user=user, text=text)


def base_dir(job):
    reg_key = job["wording"] if job["set"] == "main" else job["condition"]
    return ROOT / "stimuli" / "base" / f"{job['scenario_id']}_{job['voice']}_{reg_key}"


def build(job):
    wav = ROOT / "stimuli" / "wav" / f"{job['clip_id']}.wav"
    mp3 = ROOT / "stimuli" / "mp3" / f"{job['clip_id']}.mp3"
    meta = synth.make_clip(job["text"], job["voice"], synth.DELIVERIES[job["delivery"]], wav, base_dir(job))
    synth.to_mp3(wav, mp3)
    feats = acoustics.features(wav, job["text"], job["voice"])
    viz = acoustics.viz_data(wav, job["voice"])
    viz.update(phrases=meta["phrases"], words=synth.word_timings(meta["phrases"]))
    synth.save_json(viz, ROOT / "data" / "viz" / f"{job['clip_id']}.json")
    row = {**job, **{f"txt_{k}": v for k, v in text_features(job["text"]).items()}, **{f"ac_{k}": v for k, v in feats.items()}}
    return row, {job["clip_id"]: meta}


def main():
    all_jobs = list(jobs())
    rows, metas = [], {}
    seen = set()
    for j in all_jobs:  # render base phrases once, serially (clips sharing a base must not race)
        if base_dir(j) not in seen:
            seen.add(base_dir(j)); synth.render_base_phrases(j["text"], j["voice"], base_dir(j))
    with ProcessPoolExecutor(max_workers=2) as ex:
        for row, meta in ex.map(build, all_jobs):
            rows.append(row); metas.update(meta)
            print(f"{row['clip_id']:<10} {row['ac_duration_s']:5.1f}s  F0 SD {row['ac_f0_sd_st']:.2f} st", flush=True)
    df = pd.DataFrame(rows).sort_values(["set", "scenario_id", "condition"])
    df.to_csv(ROOT / "data" / "clips.csv", index=False)
    (ROOT / "data" / "clips_meta.json").write_text(json.dumps(metas, indent=1))
    print(f"{len(df)} clips")


if __name__ == "__main__":
    main()
