# Video script

At most 2 minutes 40 seconds. Read it slowly. Times are a guide.

| Time | On screen | Say |
| --- | --- | --- |
| 0:00 | Title: Caretaker BharatGen | When a patient leaves hospital, they carry three papers. An old prescription, a discharge summary and a pharmacy bill. If the papers disagree, the patient can take the wrong medicine at home. |
| 0:14 | Deck slide 2, the two numbers | One study at an Indian hospital found more medicine mismatches at discharge than at admission. 1.37 per patient, against 0.85. |
| 0:26 | Deck slide 3, the three steps | Caretaker BharatGen compares the three papers. Patram reads. Plain rules compare. A pharmacist has the last word. Every paper you will see is made up. |
| 0:40 | Playground: open the workflow, add S3.pdf, press run | This is the workflow in the BharatGen Playground. I give it one scanned pack. Patram finds each paper and reads the names, dates and medicines. |
| 0:53 | S3 summary, page 1, allergy line | This patient is allergic to penicillin. |
| 0:57 | S3 summary, page 2, Augmentin row | But page two prescribes Augmentin. It contains amoxicillin, which is a penicillin. |
| 1:05 | The Check block, check 9. Use this line only if the recorded run ends in Stop | Check nine catches it, and the pack ends in Stop. The pharmacist calls the doctor before the patient goes home. |
| 1:15 | S2 old prescription, then the new list | Here is a quieter mistake. The thyroid tablet is on the old prescription. It is not on the new list, and nobody wrote that it was stopped. That should be a Review. |
| 1:30 | Contact sheet of the final packs | We made 40 test packs. 25 have one planted mistake. 15 are clean. |
| 1:39 | Deck slide 9, results | Of the packs with a mistake, {{ m.outcome.result }} ended in the right outcome. Of the packs that should stop, {{ m.stop_passed.result }} passed. Of the clean packs, {{ m.clean_flagged.result }} were flagged. |
{% if plain %}
| 1:56 | Deck slide 10, the comparison | Then we asked Patram the same thing in one plain question. It said Pass to every pack it could take, even the seven dangerous ones. |
{% endif %}
| 2:04 | Deck slide 11, limits | There are limits. Our handwriting is a neat font. We tested 33 medicines. We do not check drug interactions. A person must still look at every Review and Stop. |
| 2:19 | Demo page, downloads | The workflow file and all the packs are on our page, so you can run the same test. Next, we want Care Taker's reminder calls to start only from a list that passed. Thank you. |
