# Codebook: "What influenced your choice?"

Each explanation can receive several codes. Code what the listener **says**, not what you think drove their choice. Coders work from `data/coding/coding_sheet.csv`, which is shuffled and hides the comparison and condition.

| Code | Name | Apply when the listener mentions… | Example | Not this code |
|---|---|---|---|---|
| WORD | Conversational wording | phrasing, register, formality, contractions, being addressed directly, "sounded like a person talking" (about the words) | "B talked to me like a person, A sounded like a manual." | Voice sound → VOX |
| EMO | Emotional appropriateness | empathy, acknowledging feelings, warmth that fits (or doesn't fit) the situation | "B actually acknowledged I was nervous." | General friendliness of voice → VOX |
| VOX | Vocal delivery | intonation, melody, monotone, liveliness, voice quality, expressiveness | "A was so flat and robotic." | Speed or pauses → TIME |
| INFO | Informational content | usefulness, clarity of advice, accuracy, completeness, specificity | "B gave a clearer first step." | — |
| TIME | Timing and pacing | speed, pauses, rhythm, length, "took too long" | "The pauses in A made it easier to follow." | — |
| ART | Distracting artifacts | glitches, buzz, unnatural jumps, mispronunciations, "sounded processed" | "B had a weird warble in the voice." | Just "robotic" without a specific glitch → VOX |
| OTH | Other or unclear | position ("picked the first"), guessing, no reason, off-topic | "No idea, both fine." | — |

## Procedure

1. Both coders code a shared training set of 20 explanations, discuss disagreements, and refine the definitions above. Record any change.
2. Both coders independently code all remaining explanations.
3. Compute Cohen's κ per code: `python -m btw.coding kappa filled.csv`. Target κ ≥ 0.70. A code below 0.60 is revised and recoded.
4. Disagreements are resolved by discussion. Report the pre-discussion κ, not the post-discussion one.
5. Report code frequencies by comparison type: wording comparisons versus delivery comparisons. A listener who cites VOX on a wording-only comparison is informative about what people *think* drove their choice.
