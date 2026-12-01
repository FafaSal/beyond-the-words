# Running the listening study

## Hosting

`site/` is deployed to GitHub Pages by `.github/workflows/pages.yml`. The study lives at `https://<user>.github.io/<repo>/study/`.

The study needs to be served over HTTP. Opening the file directly won't work. To test locally:

```bash
cd site && python -m http.server
```

Then open `http://localhost:8000/study/?pid=P01`.

## Assigning participants

| Link | Study |
|---|---|
| `study/?pid=P01` … `study/?pid=P36` | Main study. Each ID is one row of the balanced design: send each ID to exactly one person. |
| `study/?study=agreement&pid=A01` … `A36` | Warmth-vs-agreement study (8 trials, about 6 minutes). |

Without `pid`, a plan is chosen at random and flagged `assigned_randomly: true`. Avoid this for the real study, because it breaks the balance.

## Collecting data

At the end, participants see a completion code and buttons to download JSON and CSV. For unattended online collection, set `CONFIG.dataEndpoint` in `site/study/index.html` to a URL that accepts a JSON POST, such as a DataPipe→OSF endpoint. Put the files in `data/real/`, then run:

```bash
python scripts/analyze_real.py data/real/*.json
python -m btw.coding sheet data/real/*.json
```

## Before the main study

1. Edit `CONFIG.researcher`, `CONFIG.contact` and the consent text. Get ethics approval.
2. Pilot with 8–12 people, ideally in person with a short debrief interview: Were any clips unclear or glitchy? Was the question understood? How long did it take?
3. Check pilot data:
   * listening completion
   * how often people pick "no meaningful preference"
   * replay counts
   * agreement on the repeat trials
4. Freeze the protocol and the analysis plan in `docs/research_design.md`. Then start.

## Participant experience (about 25 minutes)

1. Consent
2. Volume setting
3. Headphone check (6 short tone trials)
4. Instructions and one practice pair
5. 26 trials
6. Four background questions
7. Debrief explaining the manipulation
