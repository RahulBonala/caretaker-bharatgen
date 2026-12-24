# First attempt, 24 December 2026, 6:36 PM

The first run of the 40 final packs. We do not count it, because the Playground refused some of our requests. We keep it so that you can see what we changed and why.

## What happened

- All 40 packs were sent in one batch. The Playground allows about 100 model calls a minute, and the workflow asked faster than that.
- 9 packs were hit by the message "Too many requests": P2, P3 and P19 to P25. Their readings are missing or incomplete.
- The other 31 packs all ended in the expected outcome, and every planted mistake among them was flagged by the right check.

`outcomes.csv` has every pack. `LOCK.md` is the lock this attempt ran against.

## What we changed before the counted runs

| Change | Why |
| --- | --- |
| The steps run one after another, and a failed reading is tried 5 more times, not 2 | To stay under the request limit |
| Text that Patram marks as unsure, such as `<heavy_blur>`, counts as not read | On P23 a fold hides one timing. Patram answered `<heavy_blur></heavy_blur>`, and our check took that for a real timing. The pack still went to a person, but for the wrong reason |
| A discharge summary with no readable allergy line goes to a person | The same gap, found by testing the rules with missing values |
| The example brands in our questions are made up now | "Pan D" was one of our examples. On P4 the bill says "Pan 40 mg" and Patram read "Pan D" |

The packs, the cases and the expected outcomes did not change. The new version got all 15 sample and practice packs right before it was locked again.
