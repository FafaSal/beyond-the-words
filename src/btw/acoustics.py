"""Acoustic feature extraction (Praat via parselmouth).

Per clip:
  duration_s               total clip length
  speaking_rate_syl_s      syllables / total duration (pauses included)
  articulation_rate_syl_s  syllables / phonation time (pauses excluded)
  f0_mean_hz, f0_median_hz
  f0_sd_st                 F0 standard deviation in semitones re: clip median
  f0_range_st              5th-95th percentile F0 range in semitones
  pause_count, pause_total_s, pause_mean_s, pauses_per_min, pause_ratio
  intensity_mean_db, intensity_sd_db
  hnr_db                   harmonics-to-noise ratio (voice clarity; artifact check)
  jitter_local, shimmer_local  (exploratory voice-quality measures)

Disfluencies (fillers, repetitions, self-corrections) are counted from the
transcript in stimuli.text_features; the scripted stimuli contain none, so
that measure becomes relevant only for live conversations (Phase 2).
"""
from __future__ import annotations

import numpy as np
import parselmouth
from parselmouth.praat import call

from .stimuli import syllables
from .synth import VOICES, silences


def features(wav, text: str, voice: str) -> dict:
    v = VOICES[voice]
    snd = parselmouth.Sound(str(wav))
    dur = snd.duration
    pitch = snd.to_pitch(time_step=0.01, pitch_floor=v["floor"], pitch_ceiling=v["ceiling"])
    f0 = pitch.selected_array["frequency"]; f0 = f0[f0 > 0]
    st = 12 * np.log2(f0 / np.median(f0))
    sil = [(a, b) for a, b in silences(snd, min_silence=0.10) if a > 0.02 and b < dur - 0.02]
    pause_total = sum(b - a for a, b in sil)
    syl = sum(syllables(w) for w in text.split())
    inten = snd.to_intensity(minimum_pitch=v["floor"])
    iv = inten.values[0]; iv = iv[iv > np.max(iv) - 30]
    hnr = call(snd.to_harmonicity_cc(0.01, v["floor"], 0.1, 1.0), "Get mean", 0, 0)
    pp = call(snd, "To PointProcess (periodic, cc)", v["floor"], v["ceiling"])
    jitter = call(pp, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3)
    shimmer = call([snd, pp], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
    edge = 0.3  # designed edge silence (2 x 0.15 s) is not speech
    return {
        "duration_s": dur,
        "speaking_rate_syl_s": syl / dur,
        "articulation_rate_syl_s": syl / max(1e-6, dur - pause_total - edge),
        "f0_mean_hz": float(f0.mean()), "f0_median_hz": float(np.median(f0)),
        "f0_sd_st": float(st.std()),
        "f0_range_st": float(np.percentile(st, 95) - np.percentile(st, 5)),
        "pause_count": len(sil), "pause_total_s": pause_total,
        "pause_mean_s": pause_total / len(sil) if sil else 0.0,
        "pauses_per_min": 60 * len(sil) / dur, "pause_ratio": pause_total / dur,
        "intensity_mean_db": float(iv.mean()), "intensity_sd_db": float(iv.std()),
        "hnr_db": float(hnr), "jitter_local": float(jitter), "shimmer_local": float(shimmer),
    }


def viz_data(wav, voice: str, n_env=480) -> dict:
    """Compact series for the interactive anatomy figure."""
    v = VOICES[voice]
    snd = parselmouth.Sound(str(wav))
    x = snd.values[0]
    bins = np.array_split(np.abs(x), n_env)
    env = [round(float(b.max()), 3) for b in bins]
    pitch = snd.to_pitch(time_step=0.02, pitch_floor=v["floor"], pitch_ceiling=v["ceiling"])
    f = pitch.selected_array["frequency"]
    ts = pitch.xs()
    return {"duration": round(snd.duration, 3), "envelope": env,
            "pitch": [[round(float(t), 2), round(float(h), 1)] for t, h in zip(ts, f) if h > 0]}
