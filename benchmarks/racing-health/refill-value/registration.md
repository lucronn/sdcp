# How much is another refill worth?

The frozen reader in issue 154 avoided five crashes. A genuine refill also took it off the scoring stripe on road E. The revised entrant keeps the original pickup price at or below half health. Above half it discounts that price by twice the missing fraction. At three-quarters health a refill gets half its earlier credit. The route planners still see the same health, hazards and pixels. [Frozen notebook hashes](builds.json) · [Exact change from the reader](planner.patch)

Each Linux worker runs three notebooks on the same course. R is the current release (857bc765), B is the crash-free refill reader (d1798179), and T is the revised trial (fbaec698). The first attempts and their full camera and control timelines are retained.

| Course | Seed | Seconds per entrant | Order |
| --- | ---: | ---: | --- |
| E | 173205 | 120 | R, B, T |
| F | 223607 | 120 | B, T, R |
| O | 467903 | 120 | T, R, B |
| P | 479583 | 120 | R, T, B |
| Standard | stock | 30 | B, R, T |
| Q · new | 517157 | 120 | T, B, R |
| R · new | 263350 | 120 | R, B, T |
| S · new | 410563 | 120 | B, T, R |

I selected the three held-out seeds with Python’s Random(15520261223).sample(range(100000, 1000000), 3) before playing the courses. Each road uses its own opening fingerprint. Points are the highest score pictured in one life, including printed crash cards.

A qualifying trial must gain at least three points over B on E and at least match R there. It must finish all five familiar roads without a crash and match the higher familiar total. Across the three new roads it must match the better score total and the lower crash count of its two comparators. All official decisions must arrive and replay exactly. If clocks are the only remaining uncertainty, register one independent repeat on the affected course and retain all first attempts. Before a release change, verify the three other standard games, both notebook output layouts and the installed test suite. [Executable checks](results.py)

The revised entrant also runs once on Mac F, paired with the two earlier recorded baseline notebooks. [Timestamped cross-host check](https://github.com/lucronn/sdcp/issues/155#issuecomment-7983014714).
