# Every run of the 40 final packs

| When, IST | What | Counted? |
| --- | --- | --- |
| 24 December 2026, 6:36 PM | First attempt. It hit the Playground's limit of 100 model calls a minute, and 9 packs came back incomplete. See `attempt-1/` | No |
| 24 December 2026, 6:44 PM | Run 1, after four changes and a new lock. All 40 packs finished. See `final-1.md` | Yes |
| 24 December 2026, 6:48 PM | Second run, cut off after 15 packs. We had reached the other limit, 1,000 model calls in any 24 hours. The 15 packs that finished, C1 to C15, ended in the same outcome as in run 1. The other 25 were not read | No |

`raw/` holds what Patram read in the counted run. `final-1-misreads.csv` lists every value it got wrong.
