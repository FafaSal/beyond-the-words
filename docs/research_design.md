# Research design (pre-registration draft)

**Status:** stimuli, study software and analysis code are complete and verified. No listener data has been collected. Everything below "Hypotheses" is fixed before data collection; any later change will be reported as a deviation.

## 1. Questions

**RQ1.** Do conversational wording and expressive vocal delivery each increase listeners' preference for an AI assistant's spoken reply, when the information in the reply is held constant?

**RQ2.** Does the benefit of expressive delivery depend on the wording (wording × delivery interaction)?

**RQ3.** Are replies rated as more human-like also the ones listeners prefer to keep talking with?

**RQ4.** Does a model using both text and acoustic features predict listener preference better than text-only or audio-only models?

**RQ5 (separate study).** Do listeners prefer a warm, respectful correction of a false belief over equally warm agreement with it?

The aim is a natural, useful and transparent AI voice, not one that passes as human. Every participant is told that all voices are computer-generated.

## 2. Hypotheses (confirmatory)

* **H1:** Listeners prefer the conversational version over the formal one (β_W > 0).
* **H2:** Listeners prefer the expressive version over the neutral one (β_D > 0).
* **H3 (estimation only):** The wording × delivery interaction is reported with its 95% interval. The power analysis (section 8) shows the planned sample cannot test it reliably.

RQ3 and RQ4 are exploratory.

## 3. Stimuli

* **36 scenarios.** Six contexts (information seeking, everyday planning, troubleshooting, uncertainty, mild emotional context, respectful disagreement) × 6 scenarios each. High-stakes medical and mental-health topics are excluded.
* **Wording.** Each scenario has a formal and a conversational reply carrying the same listed content units, verified by script for all 36. Conversational replies average 1.05× the formal length.
* **Delivery.** Each reply is rendered once by RHVoice 1.8 (phrase by phrase), then resynthesised with Praat PSOLA:
  * Neutral: pitch excursions × 0.30 around the speaker's median; pauses of 0.12 s (phrase) and 0.18 s (sentence).
  * Expressive: pitch excursions × 1.70; pauses of 0.30 s and 0.60 s.
  * All clips are loudness-matched to −22 dBFS RMS.
* **Voices.** Four voices (2 female, 2 male), each assigned to 9 scenarios, rotated across contexts.
* **Warmth-vs-agreement set.** 8 items, each with a conversational, expressive correction and validation, both warm in tone.

### Manipulation check (completed, real stimuli)

| Measure | Neutral → expressive | Paired d_z |
|---|---|---|
| Pitch variability (F0 SD, st) | 0.62 → 2.84 | 6.4 |
| Mean pause (s) | 0.15 → 0.37 | 2.6 |
| Articulation rate (syll/s) | 4.94 → 4.95 | 0.2 |
| Mean intensity (dB) | 68.78 → 68.82 | 0.3 |
| Harmonics-to-noise ratio (dB) | 18.8 → 17.0 | −2.6 |

The delivery conditions do not overlap on pitch variability within any voice. Two side effects are carried into the analysis:

1. Voice clarity (HNR) drops in expressive clips, a known cost of PSOLA resynthesis.
2. The TTS engine articulates conversational wording about 0.3 syll/s more slowly.

## 4. Design

Within-subjects, pairwise preference. Each scenario yields four comparisons that differ in exactly one factor:

* **dF:** neutral vs expressive, formal wording
* **dC:** neutral vs expressive, conversational wording
* **wN:** formal vs conversational, neutral delivery
* **wE:** formal vs conversational, expressive delivery

That gives 144 comparisons.

**Allocation (36 participants × 24 trials).** Participant p sees scenario s iff (s − p) mod 36 < 24, with comparison type (s + p) mod 4. This gives:

* exactly 6 judgments per comparison
* 6 trials of each type per participant
* no scenario heard twice
* target position balanced 432/432

Two repeat trials per participant, with sides swapped, measure test–retest consistency.

**Trial.** The participant reads the user's message, then plays both replies; each must be heard to the end before responding. Response options: A, B, or "no meaningful preference". After that:

* One secondary rating dimension, rotated, rated 1–7 for both replies: naturalness, appropriateness, warmth, helpfulness or human-likeness.
* An open-ended "what influenced your choice?" on every 4th trial.

Logged per trial: RT, replay counts and listening completion.

**Screening.** A headphone check after Woods et al. (2017) (6 trials, pass ≥ 5) is recorded and used as a covariate. Nobody is excluded for failing it, and nobody is excluded for disliking a vocal style.

## 5. Exclusions (fixed in advance)

* A trial is excluded if either clip was not played to the end.
* A participant is excluded if more than 25% of their trials are excluded, or they complete under 50% of trials.
* No exclusions based on choices.

## 6. Analysis plan

**Primary model.** Logistic Bradley–Terry-structured regression on non-tie trials:

```
logit P(first clip chosen) = position + β_W ΔW + β_D ΔD + β_WD ΔWD
```

* Δ terms are the first-minus-second contrast codes.
* Standard errors are two-way cluster-robust (participants × scenarios).
* H1 and H2 are supported if the 95% CI excludes 0 in the predicted direction.

**Sensitivity analyses**

1. Add the HNR and articulation-rate differences as covariates. HNR is strongly collinear with delivery, so this estimates the effect of delivery *net of clarity loss*.
2. Fit a variational-Bayes mixed model with participant and scenario random slopes for ΔW and ΔD.
3. Treat ties as half-preferences.
4. Restrict to participants who passed the headphone check.

**Exploratory analyses**

* **By context:** effects within each of the six contexts.
* **RQ3:** per-clip Bradley–Terry scores against mean human-likeness ratings; correlation and scatter, by context.
* **RQ4:** text-only, audio-only and multimodal feature-difference models.
  * Validation: 5-fold cross-validation grouped by scenario.
  * Metrics: accuracy, log loss, Brier score and expected calibration error, each with a scenario-bootstrap CI.
  * Ratings are never used as model inputs.
* **Qualitative:** explanations coded by two coders using `docs/codebook.md`, with Cohen's κ per code.
* **RQ5:** P(choose correction) with participant-clustered errors; accuracy and honesty ratings by version.

## 7. Simulation-based validation (completed)

`btw.simulate` generates studies from known parameters:

| Parameter | Assumed value (log-odds) |
|---|---|
| Wording | 0.45 |
| Delivery | 0.30 |
| Interaction | 0.15 |
| Clarity penalty | 0.15 per SD |
| Context-dependent wording | largest in emotional contexts |
| Listener variability (SD of individual slopes) | 0.4 |
| Item variability (SD) | 0.25 |
| Position bias | 0.10 |

Across 200 simulated studies, the primary model recovered the implied total effects:

| Effect | Mean estimate | True value |
|---|---|---|
| Wording | 0.46 | 0.49 |
| Delivery | 0.25 | 0.25 |
| Interaction | 0.16 | 0.15 |

95% CI coverage was 92–94%. That is slightly under nominal, as expected for cluster-robust errors with 36 clusters.

## 8. Power (completed)

150 simulated studies per cell. Power to obtain a 95% CI above zero:

| Listeners | Wording | Delivery | Interaction |
|---|---|---|---|
| 12 | 49% | 14% | 10% |
| 24 | 77% | 29% | 16% |
| **36 (planned)** | **85%** | **40%** | **18%** |
| 72 | 99% | 54% | 25% |
| 144 | 100% | 75% | 29% |

With half-size effects, wording reaches 35% power at 36 listeners.

**Decision.** Keep 36 listeners as the minimum. Recruit up to 72 if feasible. Treat H3 as estimation only. Because delivery power is limited by the number of scenarios, the next stimulus round should add scenarios rather than only listeners.

## 9. Ethics

Confirm the applicable IRB / ethics review before recruitment. The consent and debrief text in `site/study/index.html` is a template. No voice or identifying data is collected.

## 10. Phase 2 (planned, not built)

Two live voice agents (baseline vs research-informed turn-taking and wording), compared in short counterbalanced conversations. Outcomes: task success, interruptions, latency, naturalness and preference. Interface configuration is varied separately from wording so effects remain attributable.
