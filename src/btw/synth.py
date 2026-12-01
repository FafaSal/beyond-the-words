"""Stimulus generation: one base rendering per text, then controlled delivery
by pitch-synchronous overlap-add (PSOLA) resynthesis in Praat.

Why resynthesis rather than asking a TTS engine for an "expressive" style:
the neutral and expressive versions of a response are made from the SAME
recording, so the voice, words, segment timing and articulation rate are
identical. Only two things change:

  1. Pitch dynamics: F0 excursions around the speaker's median are scaled in
     the log (semitone) domain, compressed for NEUTRAL, expanded for EXPRESSIVE.
  2. Pausing: internal silences are rebuilt with fixed lengths, short and
     uniform for NEUTRAL, longer at sentence than at phrase boundaries for
     EXPRESSIVE.

Every clip is then loudness-matched, so intensity differences cannot explain
preferences. The TTS backend is swappable: `render_base()` is the only
engine-specific function.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import parselmouth
import soundfile as sf
from parselmouth.praat import call

from .stimuli import syllables

VOICES = {  # RHVoice 1.8 English voices shipped with Ubuntu 24.04
    "slt": {"label": "Voice 1 (female, US)", "floor": 100, "ceiling": 400},
    "clb": {"label": "Voice 2 (female, US)", "floor": 100, "ceiling": 400},
    "bdl": {"label": "Voice 3 (male, US)", "floor": 60, "ceiling": 250},
    "alan": {"label": "Voice 4 (male, Scottish)", "floor": 60, "ceiling": 250},
}


@dataclass(frozen=True)
class Delivery:
    name: str
    f0_range_scale: float        # exponent on (F0 / median); 1 = unchanged
    sentence_pause_s: float      # silence after . ? !
    phrase_pause_s: float        # silence at , ; :
    edge_silence_s: float = 0.15


NEUTRAL = Delivery("neutral", f0_range_scale=0.30, sentence_pause_s=0.18, phrase_pause_s=0.12)
EXPRESSIVE = Delivery("expressive", f0_range_scale=1.70, sentence_pause_s=0.60, phrase_pause_s=0.30)
DELIVERIES = {"neutral": NEUTRAL, "expressive": EXPRESSIVE}
TARGET_RMS_DBFS = -22.0
SR = 24000


def render_base(text: str, voice: str, out_wav: Path) -> None:
    """Engine-specific step. Replace this function to use another TTS."""
    exe = shutil.which("RHVoice-test")
    if not exe:
        raise RuntimeError("RHVoice not installed: sudo apt-get install rhvoice rhvoice-english")
    subprocess.run([exe, "-p", voice, "-o", str(out_wav)], input=text.encode(), check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def silences(snd: parselmouth.Sound, min_silence=0.12, threshold_db=-30.0):
    """Return (start, end) of silent intervals, using Praat's silence detector."""
    tg = call(snd, "To TextGrid (silences)", 100, 0.0, threshold_db, min_silence, 0.05, "silent", "sounding")
    out = []
    for i in range(1, call(tg, "Get number of intervals", 1) + 1):
        if call(tg, "Get label of interval", 1, i) == "silent":
            out.append((call(tg, "Get start time of interval", 1, i), call(tg, "Get end time of interval", 1, i)))
    return out


def scale_pitch(snd: parselmouth.Sound, k: float, floor: float, ceiling: float) -> parselmouth.Sound:
    pitch = snd.to_pitch(time_step=0.01, pitch_floor=floor, pitch_ceiling=ceiling)
    med = call(pitch, "Get quantile", 0, 0, 0.5, "Hertz")
    manip = call(snd, "To Manipulation", 0.01, floor, ceiling)
    tier = call(manip, "Extract pitch tier")
    call(tier, "Formula", f"{med} * (self / {med}) ^ {k}")
    call([tier, manip], "Replace pitch tier")
    return call(manip, "Get resynthesis (overlap-add)")


def loudness_match(x: np.ndarray, target_dbfs=TARGET_RMS_DBFS) -> np.ndarray:
    voiced = x[np.abs(x) > 1e-3]
    rms = np.sqrt(np.mean(voiced ** 2)) if len(voiced) else 1e-6
    y = x * (10 ** (target_dbfs / 20) / rms)
    peak = np.max(np.abs(y))
    return y / peak * 0.98 if peak > 0.98 else y


def split_phrases(text: str):
    """Split at punctuation; each phrase keeps its final punctuation mark."""
    parts = [c.strip() for c in re.split(r"(?<=[,.;:?!])\s+", text.strip()) if c.strip()]
    return [(p, "sentence" if p[-1] in ".?!" else "phrase") for p in parts]


def render_base_phrases(text: str, voice: str, cache_dir: Path):
    """Render each phrase as its own utterance and return the phrase audio."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for i, (ph, kind) in enumerate(split_phrases(text)):
        f = cache_dir / f"{i:02d}.wav"
        if not f.exists():
            render_base(ph, voice, f)
        snd = parselmouth.Sound(str(f))
        sil = silences(snd, min_silence=0.03)
        a = sil[0][1] if sil and sil[0][0] <= 0.01 else 0.0          # trim edges
        b = sil[-1][0] if sil and sil[-1][1] >= snd.duration - 0.01 else snd.duration
        out.append((ph, kind, snd.values[0][int(a * snd.sampling_frequency):int(b * snd.sampling_frequency)],
                    int(snd.sampling_frequency)))
    return out


def make_clip(text: str, voice: str, delivery: Delivery, wav_out: Path, base_cache: Path) -> dict:
    """Base phrases -> concatenation with designed pauses -> PSOLA pitch scaling
    -> loudness matching. Returns generation metadata and exact phrase timings."""
    v = VOICES[voice]
    phrases = render_base_phrases(text, voice, base_cache)
    sr = phrases[0][3]
    fade = int(0.006 * sr)
    pieces, timing, t = [np.zeros(int(delivery.edge_silence_s * sr))], [], delivery.edge_silence_s
    for i, (ph, kind, x, _) in enumerate(phrases):
        x = x.copy()
        if len(x) > 2 * fade:
            x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
        pieces.append(x)
        timing.append({"text": ph, "kind": kind, "t0": round(t, 3), "t1": round(t + len(x) / sr, 3)})
        t += len(x) / sr
        gap = delivery.edge_silence_s if i == len(phrases) - 1 else (
            delivery.sentence_pause_s if kind == "sentence" else delivery.phrase_pause_s)
        pieces.append(np.zeros(int(gap * sr)))
        t += gap
    joined = parselmouth.Sound(np.concatenate(pieces), sampling_frequency=sr)
    shaped = scale_pitch(joined, delivery.f0_range_scale, v["floor"], v["ceiling"])
    y = loudness_match(shaped.values[0])
    wav_out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(wav_out, y, sr, subtype="PCM_16")
    return {"engine": "RHVoice 1.8.0 (Ubuntu 24.04 package)", "voice": voice, "delivery": asdict(delivery),
            "psola": {"time_step": 0.01, "floor_hz": v["floor"], "ceiling_hz": v["ceiling"]},
            "loudness_rms_dbfs": TARGET_RMS_DBFS, "sample_rate": sr, "phrases": timing}


def to_mp3(wav: Path, mp3: Path, kbps=48):
    mp3.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-codec:a", "libmp3lame",
                    "-b:a", f"{kbps}k", str(mp3)], check=True)


def word_timings(phrases: list) -> list:
    """Word onsets within each phrase, proportional to syllable count. Phrase
    boundaries are exact (phrases are rendered separately); within-phrase word
    times are an approximation, not a forced alignment."""
    out = []
    for p in phrases:
        ws = p["text"].split()
        syl = np.array([syllables(w) for w in ws], float)
        edges = p["t0"] + (p["t1"] - p["t0"]) * np.concatenate([[0], np.cumsum(syl) / syl.sum()])
        out += [{"w": w, "t0": round(float(edges[i]), 3), "t1": round(float(edges[i + 1]), 3)} for i, w in enumerate(ws)]
    return out


def save_json(obj, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2))
