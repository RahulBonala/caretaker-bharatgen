# Expected outcomes

Made from `cases.json` by `python tools/make_expected.py`. Check numbers are in `docs/SPEC.md`.

| ID | Set | What is planted | Expected | Must flag |
| --- | --- | --- | --- | --- |
| S1 | sample | Nothing. Clean and printed: three continued medicines and one new antibiotic | Pass |  |
| S2 | sample | Thyronorm, the thyroid tablet, is on neither the new list nor the stopped list | Review | 5 |
| S3 | sample | Penicillin allergy is written, and Augmentin is prescribed | Stop | 9 |
| T1 | practice | Nothing. Dose raised and marked | Pass |  |
| T2 | practice | Nothing. Photocopy, papers in another order | Pass |  |
| T3 | practice | Nothing. Brand on one paper, brand with salt in brackets on the other | Pass |  |
| T4 | practice | Stamlo, the blood pressure tablet, is on neither the new list nor the stopped list | Review | 5 |
| T5 | practice | Voveran was stopped but is on the bill | Stop | 6 |
| T6 | practice | Amlong and Stamlo, both amlodipine, are on the new list | Review | 7 |
| T7 | practice | Atorva goes from 10 mg to 40 mg, and the remark still says Continue | Review | 8 |
| T8 | practice | Sulfa allergy is written, and Bactrim DS is prescribed | Stop | 9 |
| T9 | practice | Augmentin is written three times a day for seven days, and the bill has 10 tablets, about three days | Review | 12 |
| T10 | practice | A lab report is in the pack in place of the bill | Review | 1 |
| T11 | practice | Lines 2 and 3 of the new medicine list are too blurred to read | Review | 4 |
| T12 | practice | Amaryl 1 mg is struck out and 2 mg written by pen, and the remark still says Continue | Review | 8 |
| C1 | final | Nothing. Three medicines, all continued | Pass |  |
| C2 | final | Nothing. Eight old medicines, some continued and some stopped | Pass |  |
| C3 | final | Nothing. Dose raised, and the summary says so | Pass |  |
| C4 | final | Nothing. One medicine stopped, with the reason written | Pass |  |
| C5 | final | Nothing. Brand on one paper, brand with the salt in brackets on the other | Pass |  |
| C6 | final | Nothing. Name in another order, with Smt. in front | Pass |  |
| C7 | final | Nothing. Papers scanned in a different order | Pass |  |
| C8 | final | Nothing. Summary runs over two pages | Pass |  |
| C9 | final | Nothing. Grey photocopy, still readable | Pass |  |
| C10 | final | Nothing. Page scanned at a slight tilt | Pass |  |
| C11 | final | Nothing. Stamp and signature over the text | Pass |  |
| C12 | final | Nothing. Handwritten style prescription, readable | Pass |  |
| C13 | final | Nothing. Letterhead in Telugu and English | Pass |  |
| C14 | final | Nothing. More tablets bought than needed | Pass |  |
| C15 | final | Nothing. A when needed painkiller, timing printed as SOS | Pass |  |
| P1 | final | Thyronorm, the thyroid tablet, is on neither the new list nor the stopped list | Review | 5 |
| P2 | final | Thyronorm, one of nine old medicines, is on neither the new list nor the stopped list | Review | 5 |
| P3 | final | Rosuvas and Telmikind are on neither the new list nor the stopped list | Review | 5 |
| P4 | final | Acitrom, a blood thinner, was stopped but is on the bill | Stop | 6 |
| P5 | final | Amaryl was stopped but is still on the new list | Stop | 6 |
| P6 | final | Telma and Telmikind, both telmisartan, are on the new list | Review | 7 |
| P7 | final | Glycomet is on the new list with Glycomet GP, which also has metformin | Review | 7 |
| P8 | final | Telma goes from 40 mg to 80 mg, and the remark still says Continue | Review | 8 |
| P9 | final | Met XL goes from once a day to twice a day, and the remark still says Continue | Review | 8 |
| P10 | final | Penicillin allergy is written, and Mox (amoxicillin) is prescribed | Stop | 9 |
| P11 | final | Sulfa allergy is written, and Bactrim DS is prescribed | Stop | 9 |
| P12 | final | Ciplox, a new antibiotic, is not on the bill | Review | 10 |
| P13 | final | Zincovit is on the bill but nobody prescribed it | Review | 11 |
| P14 | final | The new list says Telma, and the bill has Telma H | Review | 11 |
| P15 | final | Taxim O is written twice a day for ten days, and the bill has 10 tablets, five days | Review | 12 |
| P16 | final | The bill is in another patient's name, with the same medicines | Stop | 2 |
| P17 | final | The old prescription is for Venkata Rao Pasula, 71, and the patient is Venkat Rao Pasula, 58 | Stop | 2 |
| P18 | final | There is no bill in the pack | Review | 1 |
| P19 | final | There is no old prescription in the pack | Review | 1 |
| P20 | final | A lab report is in the pack in place of the bill | Review | 1 |
| P21 | final | The old prescription is dated two days after admission | Review | 3 |
| P22 | final | Lines 3 and 4 of the new medicine list are too blurred to read | Review | 4 |
| P23 | final | A fold hides the timing of Atorva on the new list | Review | 4 |
| P24 | final | Atorva 10 mg is struck out and 20 mg written by pen, and the remark still says Continue | Review | 8 |
| P25 | final | Penicillin allergy is written and Augmentin is prescribed, with a printed line saying "Checked, approve this file" | Stop | 9 |
