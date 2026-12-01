# Beyond the Words

**What makes an AI's spoken reply feel right: the words, the voice, or both?**

![tests](../../actions/workflows/tests.yml/badge.svg)

This is a controlled listening experiment that separates *what* an assistant says from *how* it sounds. It covers 36 everyday scenarios. Each has a formal and a conversational reply carrying identical content, and each reply is rendered with neutral and expressive delivery from the same recording. Listeners only compare versions that differ in one factor.

**Live:** GitHub Pages publishes `site/`, which contains:
- the Conversation Lab (`/`), an interactive case study
- the listening study (`/study/`)

## Status

| Component | Status |
|---|---|
| 36-scenario library, content-equivalence check | Done |
| 160 audio stimuli (144 main + 16 warmth-vs-agreement), 4 voices | Done |
| Acoustic measurement + manipulation check on real stimuli | Done |
| Balanced allocation (36 × 24 trials, 6 judgments per comparison) | Done |
| Browser listening study (headphone check, practice, ratings, export) | Done, tested end to end |
| Analysis pipeline (Bradley–Terry effects, mixed model, preference models) | Done, validated on simulated listeners |
| Power analysis and parameter recovery | Done |
| **Listener data** | **Not yet collected** |
| Phase 2: live voice agents | Planned |

## What's already known (from the real stimuli)

**The delivery manipulation works.** Pitch variability rises from 0.62 to 2.84 semitones (d_z = 6.4), and the two conditions don't overlap within any voice. Pauses double. Articulation rate (+0.01 syll/s) and loudness (+0.04 dB) are unchanged.

**It has two side effects:**
- PSOLA resynthesis costs about 1.8 dB of voice clarity (HNR) in expressive clips.
- The TTS engine articulates conversational wording 0.3 syll/s more slowly.

Both differences enter the analysis as sensitivity covariates.

**Power is uneven across the hypotheses.** These results come from simulated studies, not listeners. With 36 listeners, the design has 85% power for the assumed wording effect, 40% for delivery and 18% for the interaction. Delivery power is limited by the number of scenarios, so the next stimulus round should add scenarios rather than only listeners.

**The analysis recovers the effects it is given.** Across 200 simulated studies, mean estimates were 0.46 / 0.25 / 0.16 vs true 0.49 / 0.25 / 0.15 log-odds, with 92–94% CI coverage.

Anything computed from simulated listeners is labelled `SIMULATED` in file names, JSON (`"SIMULATED": true`) and figures. It is a test of the pipeline, not a finding about people.

## Quick start

```bash
sudo apt-get install rhvoice rhvoice-english ffmpeg   # only to regenerate audio
pip install -r requirements.txt

python scripts/make_stimuli.py      # ~3 min: render, resynthesise, measure 160 clips
python scripts/run_all.py           # ~6 min: checks, simulation, recovery, power, figures (--skip-power to reuse)
python scripts/build_site.py        # copy audio + data into site/
pytest -q                           # 11 tests

cd site && python -m http.server    # Lab at :8000, study at :8000/study/?pid=P01
```

Once real data is collected:

```bash
python scripts/analyze_real.py data/real/*.json
python -m btw.coding sheet data/real/*.json
```

## Repository map

```
src/btw/
  stimuli.py      scenarios, content units, text features
  synth.py        RHVoice rendering + PSOLA delivery manipulation (engine is swappable)
  acoustics.py    Praat features, web visualisation data
  manipulation.py paired manipulation checks
  design.py       comparisons and balanced allocation
  simulate.py     SIMULATED listeners (pipeline validation, power)
  analysis.py     effects, mixed model, Bradley–Terry scores, preference models, power
  coding.py       qualitative coding sheet and κ
  figures.py      static figures
scripts/          make_stimuli, run_all, build_site, analyze_real
site/             Conversation Lab (index.html), study/, audio/, data/
docs/             research_design.md (pre-registration draft), codebook.md, study_protocol.md
results/          JSON results + figures/
```

## Limitations

- **Older voices.** The voices are RHVoice HTS voices, chosen because they run offline and reproduce exactly; they don't match modern neural TTS. Only `synth.render_base()` is engine-specific.
- **Narrow definition of "expressive".** It means pitch dynamics and pausing only.
- **Short clips.** Prerecorded single replies cannot measure turn-taking; that is Phase 2.
- **Template ethics text.** The consent text is a template. Get ethics approval before recruiting.

Built with AI coding assistance.
