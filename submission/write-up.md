# Going Home Check

**Patram reads three papers, plain rules compare them, and a pharmacist has the last word.** Patram Innovision Hackathon, Track 1. Every patient and paper is made up.

## Problem

When a patient goes home, someone has to compare the old prescription, the discharge summary and the pharmacy bill by eye. Medicines get lost, doubled or mixed up between them.

- In a study of 200 inpatients at an Indian hospital, there were 1.37 unintended medicine mismatches per patient at discharge, against 0.85 at admission (Joint Commission Journal on Quality and Patient Safety, February 2026, PubMed 41419375).
- In two Mysuru hospitals, a study of 372 patients found 580 mismatches. 127 were medicines missing from the list. The largest group, 345, was drug interactions, which we do not check (Indian Journal of Pharmaceutical Education and Research, 2023, 57(1s), s153).
- The NABH hospital standards ask for this comparison at every transfer of care (6th edition, MOM.4.e).

## Approach

1. **Patram reads.** It finds which papers are in the scanned pack, then reads names, dates and medicine rows from each one.
2. **Plain rules compare.** 12 checks run in code. Is every old medicine continued or stopped? Did a stopped medicine come back? Does anything clash with a written allergy? No model is asked for an opinion, so the same reading always gives the same answer.
3. **A pharmacist decides.** Each pack ends as Pass, Review or Stop. The pharmacist looks at each flagged line, corrects a misread one, approves the list, or calls the doctor.

A medicine name or timing that cannot be read gives Review, never Pass. A pack takes 30 Playground credits and 6 model calls. 40 packs take about 3 minutes.

## How we tested

We made 55 packs that look like scans, some with stamps, tilts, photocopy marks, folds or pen corrections. 15 are for tuning. The other 40 are the test: 25 with one planted mistake and 15 clean. We locked the workflow, these 40 packs and their expected outcomes on 24 December 2026, 6:44 PM IST, before the runs we count. When the rules get the exact printed values, all 55 cases end as expected. So a wrong result in the test points to the reading step.

A first attempt that day hit the Playground's limit of 100 calls a minute, which broke 9 packs. We slowed the workflow down, fixed three smaller things we had seen, and locked it again. The packs and expected outcomes did not change. We do not count that attempt, but it is in the repo.

The baseline gives Patram the same 40 packs with one plain prompt: is this medicine list safe to go home with: pass, review or stop.

## Results

| Measure | Target | Going Home Check | One plain prompt |
| --- | --- | --- | --- |
| Packs with a planted mistake that end in the expected outcome | 23 or more of 25 | 25 of 25 (met) | TO FILL |
| Packs with a planted mistake that are flagged by the right check | 22 or more of 25 | 24 of 25 (met) | It names no check |
| Packs that should stop but pass | 0 of 7 | 0 of 7 (met) | TO FILL |
| Clean packs that are flagged | 2 or fewer of 15 | 0 of 15 (met) | TO FILL |
| Packs with the same outcome in a second run | 38 or more of 40 | TO FILL | Not run |

Printed values read correctly: old prescription 100.0% (564 of 564), discharge summary 99.8% (1031 of 1033), pharmacy bill 99.2% (352 of 355).

In all, 27 of the 40 packs went to a person: the 25 with a mistake, and two clean ones, C6 and C8, where the name is not written the same way on all three papers. On C8 that is Patram's misreading of one letter.


## Where it failed

- P15. Taxim O is written twice a day for ten days, and the bill has 10 tablets, five days. Right outcome, but check 12 did not flag it.
- P15.pdf, pharmacy bill, row 1 drug: printed Taxim O, read as Taxim OD.
- C8.pdf, discharge summary, patient name: printed Sunitha Rao Kulkarni, read as Sunita Rao Kulkarni.
- P3.pdf, discharge summary, patient name: printed Manjula Vani Eturu, read as Manjula Vani Etruru.
- Patram filled in 8 values where the paper prints nothing. Packs: P2, P7, P11.
- In all, wrong outcomes: 0. Misread values: 5. The full list is in the results folder.

On P15, checks 10 and 11 still sent the pack to a pharmacist. We think our own question caused the misreading: it gives a made up brand, "Brandex OD", as an example of a full name. The workflow was locked, so we did not change it.

## Limits

- The papers are cleaner than real ones. The handwriting is a neat font, so our results say little about a real doctor's handwriting.
- The test set has 33 medicines. There is no medicine database, so a brand and a bare salt name match only when one paper prints both.
- There is no drug interaction check. The allergy check knows only penicillin, sulfa, and aspirin or similar painkillers.
- A person must still look at every Review and Stop. A Pass means that the 12 checks passed, not that the treatment is right.

## Next steps

1. Test on real papers with names removed and real handwriting, with a hospital's permission.
2. Match brands to salts with the hospital's own medicine list.
3. Connect to Care Taker, so its reminder calls start only from a list that passed.
