# Every run of the 40 final packs

| When, IST | What | Counted? |
| --- | --- | --- |
| 24 December 2026, 6:36 PM | First attempt. It hit the Playground's limit of 100 model calls a minute, and 9 packs came back incomplete. See `attempt-1/` | No |
| 24 December 2026, 6:44 PM | Run 1, after four changes and a new lock. All 40 packs finished. See `final-1.md` | Yes |
| 24 December 2026, 6:48 PM | Second run, cut off after 15 packs. We had reached the other limit, 1,000 model calls in any 24 hours. The 15 packs that finished, C1 to C15, ended in the same outcome as in run 1. The other 25 were not read | No |
| 26 December 2026, 3:54 PM | Repeat run of the locked workflow. All 40 packs finished. Outcomes, flags and readings are the same as in run 1 | Yes, as the repeat |
| 26 December 2026, 3:58 PM | One plain prompt, `workflow/baseline.json`. 20 packs hit the limit of 100 calls a minute | No |
| 26 December 2026, 4:01 PM to 4:04 PM | One plain prompt again, after adding the same 5 retries that our workflow has. The prompt did not change. 10 packs, P6 to P15, hit the limit again, so we ran those 10 once more. C2, C8 and P2 got no answer: their 4 pages do not fit in one question. The packs answered twice got the same answer | Yes, as the comparison |

`raw/` holds what Patram read in the counted run. `final-1-misreads.csv` lists every value it got wrong.
