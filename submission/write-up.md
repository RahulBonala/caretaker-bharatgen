# Going Home Check

**Patram reads three papers, plain rules compare them, and a pharmacist has the last word.** Patram Innovision Hackathon, Track 1. Every patient and paper is made up.

## Problem

When a patient goes home, someone has to compare the old prescription, the discharge summary and the pharmacy bill by eye. Medicines get lost, doubled or mixed up between them.

- In a study of 200 inpatients at an Indian hospital, there were 1.37 unintended medicine mismatches per patient at discharge, against 0.85 at admission (PubMed 41419375).
- In two Mysuru hospitals, a study of 372 patients found 580 mismatches. 127 were medicines missing from the list. The largest group, 345, was drug interactions, which we do not check (Indian Journal of Pharmaceutical Education and Research, 2023, 57(1s), s153).
- The NABH hospital standards ask for this comparison at every transfer of care (6th edition, MOM.4.e).

## Approach

1. **Patram reads.** It finds which papers are in the scanned pack, then reads names, dates and medicine rows from each one.
2. **Plain rules compare.** 12 checks run in code. Is every old medicine continued or stopped? Did a stopped medicine come back? Does anything clash with a written allergy? No model is asked for an opinion, so the same reading always gives the same answer.
3. **A pharmacist decides.** Each pack ends as Pass, Review or Stop. The pharmacist looks at each flagged line, corrects a misread one, approves the list, or calls the doctor.

A medicine name or timing that cannot be read gives Review, never Pass. A full pack costs at most 40 Playground credits.

## How we tested

We made 55 packs that look like scans, some with stamps, tilts, photocopy marks, folds or pen corrections. 15 are for tuning. The other 40 are the test: 25 with one planted mistake and 15 clean. Lock date: TO FILL. When the rules get the exact printed values, all 55 cases end as expected. So a wrong result in the test points to the reading step.

The baseline gives Patram the same 40 packs with one plain prompt: is this medicine list safe to go home with: pass, review or stop.

## Results

| Measure | Target | Going Home Check | One plain prompt |
| --- | --- | --- | --- |
| Packs with a planted mistake that end in the expected outcome | 23 or more of 25 | TO FILL | TO FILL |
| Packs with a planted mistake that are flagged by the right check | 22 or more of 25 | TO FILL | It names no check |
| Packs that should stop but pass | 0 of 7 | TO FILL | TO FILL |
| Clean packs that are flagged | 2 or fewer of 15 | TO FILL | TO FILL |
| Packs with the same outcome in a second run | 38 or more of 40 | TO FILL | Not run |

Printed values read correctly: old prescription TO FILL, discharge summary TO FILL, pharmacy bill TO FILL.

## Where it failed

- Packs that ended wrong, and why: TO FILL
- Values that were misread, with the file: TO FILL

## Limits

- The papers are cleaner than real ones. The handwriting is a neat font, so our results say little about a real doctor's handwriting.
- The test set has 33 medicines. There is no medicine database, so a brand and a bare salt name match only when one paper prints both.
- There is no drug interaction check. The allergy check knows only penicillin, sulfa, and aspirin or similar painkillers.
- A person must still look at every Review and Stop. A Pass means that the 12 checks passed, not that the treatment is right.

## Next steps

1. Test on real papers with names removed and real handwriting, with a hospital's permission.
2. Match brands to salts with the hospital's own medicine list.
3. Connect to Care Taker, so its reminder calls start only from a list that passed.
