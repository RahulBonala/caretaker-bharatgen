# Caretaker BharatGen

Before a patient leaves hospital, this workflow compares three papers and flags medicine mistakes: the old prescription, the discharge summary and the pharmacy bill.

**Patram reads. Plain rules compare. A pharmacist has the last word.**

It runs in the BharatGen Playground workflow builder. Inside the Playground the workflow is called "Going Home Check". That was its name when we locked it before the test, so we did not change it. It is our entry for the Patram Innovision Hackathon, Track 1.

Every patient, doctor, hospital, pharmacy and paper here is made up.

![Page 1 of a sample discharge summary. The penicillin allergy is ringed in red.](docs/img/s3-summary-page-1.jpg)
![Page 2 of the same summary. Augmentin is ringed in red.](docs/img/s3-summary-page-2.jpg)

![The workflow in the Playground: Patient pack, Find each paper, Who and when, Every medicine row, 12 medicine checks, then a pharmacist or nurse when a pack is not ready.](docs/img/workflow.png)

The pages are from sample S3. The patient is allergic to penicillin. Page 2 prescribes Augmentin, which contains amoxicillin, a penicillin. The expected outcome is Stop.

## Test it in the browser

Open `docs/index.html`. Pick any of the 40 final packs, see its papers and what Patram read, change any value, and the 12 checks run again. It needs no account and no keys. You can also add photos or a PDF of your own papers, type what they say, and get a decision. The page does not run Patram itself. Patram reads your papers in the Playground.

The page runs a JavaScript copy of the 12 checks (`docs/checks.js`). `tests/test_demo.py` compares it with the Playground run: the same rules are flagged on all 40 packs.

## Run the workflow in 3 steps

1. Import `workflow/going-home-check.json` in the Playground's workflow builder.
2. Give it a pack from `packs/`, or up to 50 packs in one go. A pack of three papers costs 30 credits.
3. Compare each outcome with `cases/EXPECTED.md`. Open the flagged lines to see which check caught what.

The 40 final packs take about 3 minutes, 1,200 credits and 240 model calls. The Playground allows 100 calls a minute and 1,000 in any 24 hours, so four full runs a day is the most you can do.

To score a batch of the 40 final packs, save its download as `results/raw/final-1.json` and run:

```bash
pip install -r requirements.txt
npm install pptxgenjs
python tools/build_docs.py
```

This scores the run and fills the results in this file, the write-up, the deck, the video script and the demo page. Add `results/raw/final-2.json` for the repeat run and `results/raw/baseline.json` for the plain prompt.

## What it decides

- **Pass:** all 12 checks passed.
- **Review:** a person needs to look, for example at a dropped medicine or a line nobody can read.
- **Stop:** wrong patient, a stopped medicine that came back, or a clash with a written allergy.

The 12 checks are in `docs/SPEC.md`. They are plain rules in code. No model is asked for an opinion.

## Results

40 packs: 25 with one planted mistake and 15 clean. {% if locked %}The packs and expected outcomes were locked {{ locked }}. See `LOCK.md`.{% else %}Lock date: TO FILL{% endif %}

The run we count is from 24 December 2026, 6:44 PM IST. A first attempt, 8 minutes earlier, hit the Playground's limit on calls a minute. We changed four things and locked again. The packs and the expected outcomes stayed the same. `results/README.md` lists every run we made with the final packs, and why it counts or not.


{% include "_results.md" %}

{% if plain %}"One plain prompt" asks Patram the same thing in a single question, with no splitting and no rules: is this medicine list safe to go home with: pass, review or stop. It answered Pass for all 37 packs it could take, including all 7 dangerous ones. The other three, C2, C8 and P2, have 4 pages, too many for one question. This tests one prompt that we wrote before the test, not the best that Patram can do.{% endif %}{% if not repeated %}A repeat run the same evening was cut off after 15 packs by the Playground's limit of 1,000 calls in 24 hours. Those 15 packs ended the same way.{% else %}

A repeat run on 26 December gave the same outcomes, flags and readings on all 40 packs.{% endif %}

| Paper | Printed values read correctly |
| --- | --- |
{% for r in reading %}
| {{ r.paper }} | {{ r.share }} |
{% endfor %}

In all, 27 of the 40 packs went to a person: the 25 with a mistake, and two clean ones, C6 and C8, where the name is not written the same way on all three papers. On C8 that is Patram's misreading of one letter.

## Where it failed

{% for f in failures %}
- {{ f }}
{% endfor %}

On P15, checks 10 and 11 still sent the pack to a pharmacist. We think our own question caused the misreading: it gives a made up brand, "Brandex OD", as an example of a full name. The workflow was locked, so we did not change it.

## Limits

- The papers are made up, and cleaner than real ones. The handwriting is a neat font, so our results say little about a real doctor's handwriting.
- No nurse or pharmacist has checked our cases or rules yet.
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
| `docs/` | The demo page with the live test, and the spec |
| `tools/` | The pack maker, the checker, the scorer and the page builder |
| `results/` | Scores, what Patram read, and every run we made |
| `submission/` | Write-up, slides and video script |

Run the tests with `python -m pytest -q`.
