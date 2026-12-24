# Going Home Check

Before a patient leaves hospital, this workflow compares three papers and flags medicine mistakes: the old prescription, the discharge summary and the pharmacy bill.

**Patram reads. Plain rules compare. A pharmacist has the last word.**

It runs in the BharatGen Playground workflow builder. It is our entry for the Patram Innovision Hackathon, Track 1.

Every patient, doctor, hospital, pharmacy and paper here is made up.

![Page 1 of a sample discharge summary. The penicillin allergy is ringed in red.](docs/img/s3-summary-page-1.jpg)
![Page 2 of the same summary. Augmentin is ringed in red.](docs/img/s3-summary-page-2.jpg)

Sample S3. The patient is allergic to penicillin. Page 2 prescribes Augmentin, which contains amoxicillin, a penicillin. The expected outcome is Stop.

## Run it in 3 steps

1. Import `workflow/going-home-check.json` in the Playground's workflow builder.
2. Give it a pack from `packs/`, or up to 50 packs in one go. A full pack costs at most 40 credits.
3. Compare each outcome with `cases/EXPECTED.md`. Open the flagged lines to see which check caught what.

To score a batch of the 40 final packs, save its download as `results/raw/final-1.json` and run:

```bash
pip install -r requirements.txt
python tools/build_docs.py
```

This scores the run and fills the results in this file, the write-up, the deck, the video script and the demo page. Add `results/raw/final-2.json` for the repeat run and `results/raw/baseline.json` for the plain prompt.

## What it decides

- **Pass:** all 12 checks passed.
- **Review:** a person needs to look, for example at a dropped medicine or a line nobody can read.
- **Stop:** wrong patient, a stopped medicine that came back, or a clash with a written allergy.

The 12 checks are in `docs/SPEC.md`. They are plain rules in code. No model is asked for an opinion.

## Results

40 packs: 25 with one planted mistake and 15 clean. Lock date: TO FILL

| Measure | Target | Going Home Check | One plain prompt |
| --- | --- | --- | --- |
| Packs with a planted mistake that end in the expected outcome | 23 or more of 25 | TO FILL | TO FILL |
| Packs with a planted mistake that are flagged by the right check | 22 or more of 25 | TO FILL | It names no check |
| Packs that should stop but pass | 0 of 7 | TO FILL | TO FILL |
| Clean packs that are flagged | 2 or fewer of 15 | TO FILL | TO FILL |
| Packs with the same outcome in a second run | 38 or more of 40 | TO FILL | Not run |

"One plain prompt" gives Patram the same pack and asks: is this medicine list safe to go home with: pass, review or stop.

| Paper | Printed values read correctly |
| --- | --- |
| Old prescription | TO FILL |
| Discharge summary | TO FILL |
| Pharmacy bill | TO FILL |

## Limits

- The papers are made up, and cleaner than real ones. The handwriting is a neat font, so our results say little about a real doctor's handwriting.
- The test set has 33 medicines.
- There is no drug interaction check.
- The allergy check knows only penicillin, sulfa, and aspirin or similar painkillers.
- A person must still look at every Review and Stop. A Pass means that the 12 checks passed. It does not mean that the treatment is right.

## What is in the repo

| Folder | What it holds |
| --- | --- |
| `workflow/` | The workflow file to import, and the script that writes it |
| `cases/` | 55 made up cases and their expected outcomes |
| `packs/` | The same cases as scanned looking PDFs: 3 sample, 12 practice, 40 final |
| `tools/` | The pack maker, the checker, the scorer and the page builder |
| `results/` | Scores |
| `submission/` | Write-up, slides and video script |

Run the tests with `python -m pytest -q`.
