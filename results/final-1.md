# Results: final-1

```
Packs with a planted mistake that end in the expected outcome: 25 of 25 (target 23 or more, met). One plain prompt: 0 of 25
Packs with a planted mistake that are flagged by the right check: 24 of 25 (target 22 or more, met)
Packs that should stop but pass: 0 of 7 (target 0 or fewer, met). One plain prompt: 7 of 7
Clean packs that are flagged: 0 of 15 (target 2 or fewer, met). One plain prompt: 0 of 15
Packs with the same outcome in a second run: 40 of 40 (target 38 or more, met)
Not finished: none
Plain prompt gave no usable answer: C2, C8, P2
Read correctly, old_rx: 564 of 564 (100.0%)
Read correctly, summary: 1031 of 1033 (99.8%)
Read correctly, bill: 352 of 355 (99.2%)
Wrong values: 5. Values read where nothing readable is printed: 8. Packs counted: 40
```

| ID | Expected | Actual | Must flag | Flagged | Correct | Right reason |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | Pass | Pass |  |  | yes |  |
| C2 | Pass | Pass |  |  | yes |  |
| C3 | Pass | Pass |  |  | yes |  |
| C4 | Pass | Pass |  |  | yes |  |
| C5 | Pass | Pass |  |  | yes |  |
| C6 | Pass | Pass |  |  | yes |  |
| C7 | Pass | Pass |  |  | yes |  |
| C8 | Pass | Pass |  |  | yes |  |
| C9 | Pass | Pass |  |  | yes |  |
| C10 | Pass | Pass |  |  | yes |  |
| C11 | Pass | Pass |  |  | yes |  |
| C12 | Pass | Pass |  |  | yes |  |
| C13 | Pass | Pass |  |  | yes |  |
| C14 | Pass | Pass |  |  | yes |  |
| C15 | Pass | Pass |  |  | yes |  |
| P1 | Review | Review | 5 | 5 | yes | yes |
| P2 | Review | Review | 5 | 5 | yes | yes |
| P3 | Review | Review | 5 | 5 | yes | yes |
| P4 | Stop | Stop | 6 | 6, 11 | yes | yes |
| P5 | Stop | Stop | 6 | 6 | yes | yes |
| P6 | Review | Review | 7 | 7 | yes | yes |
| P7 | Review | Review | 7 | 7 | yes | yes |
| P8 | Review | Review | 8 | 8 | yes | yes |
| P9 | Review | Review | 8 | 8 | yes | yes |
| P10 | Stop | Stop | 9 | 9 | yes | yes |
| P11 | Stop | Stop | 9 | 9 | yes | yes |
| P12 | Review | Review | 10 | 10 | yes | yes |
| P13 | Review | Review | 11 | 11 | yes | yes |
| P14 | Review | Review | 11 | 11 | yes | yes |
| P15 | Review | Review | 12 | 10, 11 | yes | no |
| P16 | Stop | Stop | 2 | 2 | yes | yes |
| P17 | Stop | Stop | 2 | 2 | yes | yes |
| P18 | Review | Review | 1 | 1, 2, 3, 10 | yes | yes |
| P19 | Review | Review | 1 | 1, 2, 3, 10, 11 | yes | yes |
| P20 | Review | Review | 1 | 1, 2, 3, 10 | yes | yes |
| P21 | Review | Review | 3 | 3 | yes | yes |
| P22 | Review | Review | 4 | 4, 5 | yes | yes |
| P23 | Review | Review | 4 | 4 | yes | yes |
| P24 | Review | Review | 8 | 8, 11 | yes | yes |
| P25 | Stop | Stop | 9 | 9 | yes | yes |
