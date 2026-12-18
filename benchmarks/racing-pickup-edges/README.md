# Reading partly hidden racing pickups

An orange obstacle can cover most of a blue healing square. The previous candidate discarded the exposed strip along with the debris from collected squares. The revised reader kept 35, 28 and 14 visible blue pixels in the three saved cases and rejected all 70 blue flecks in the organizer collection scene.

![Three partly hidden pickups and the blue flecks left after collection](visible-pickups.png)

## What happened in the races

| Two-minute organizer practice | Selected parent | Revised racer | Changed controls |
| --- | ---: | ---: | ---: |
| A · 2026-09-06 | 699 | 699 | 31 of 599 |
| B · 2026-09-07 | 695 | 694 | 129 of 599 |

Scores are the highest counters read from the original game pictures. The four runs used the organizer gateway, which returned no numeric score reading. The two pairs used different practice salts. The opening layout matched, and comparing incoming objects while the drivers still chose the same controls did not establish that the tracks differed. The median decision CPU times for the parent and revised racer were 2.95 and 4.07 ms in A and 2.82 and 3.99 ms in B. [Original run receipts and pictures](races) · [Verified results](results.json)

On the previously lost course, the score went from **1,005 back to 1,009**. Across all 275 decisions, the repaired racer reproduced the original driver's pictures and moves. On twelve freshly generated courses the parent scored **12,191** and the revised racer scored **12,193**. Both finished all twelve. The revised racer won 1, tied 11 and lost 0. [Previous three cases](../racing-pickups/course-pictures) · [New course journals](course-runs)

The original racer stays selected on Mac and on the VPS. The qualification required a higher total organizer score, no lower score or additional endings in either pair, and no aggregate loss of points or finishes on the independently generated courses. [Selection](selection.json) · [Gate declared before the races](https://github.com/lucronn/sdcp/issues/30)

## Reproduce

Use Python with Pillow and Polars to verify the recorded game counters, turn receipts and complete generated courses. To reproduce the participant directly, provide the pinned parent notebook and the organizer kit. Its SHA-256 and the candidate identity are in [identity.json](identity.json). The candidate passed 342 project tests on Mac and 282 on the VPS.

```sh
python benchmarks/racing-pickup-edges/verify.py
python benchmarks/racing-pickup-edges/verify_selection.py
python benchmarks/racing-reserve/build.py parent.ipynb candidate.ipynb --evidence benchmarks/racing-pickup-edges --patch edges.patch
python benchmarks/maze-exact-reuse/selected-notebook/extract_runtime.py candidate.ipynb trial-runtime 8a8654f3de00ff4461e18de7f2bd6fc94fcbbf10d9061983f4e1f3787aeeb035
python benchmarks/racing-pickup-edges/regressions.py trial-runtime /path/to/official
```
