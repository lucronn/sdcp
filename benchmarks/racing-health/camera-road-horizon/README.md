# How much of the road can the racer see?

The racer plans 26 ticks ahead. Holding its current height, it could see all 26 on the difficult turn on Z3. On V it could see 17. The new notebook checks that distance before deciding to leave the scoring stripe to avoid the next obstacles. [Original camera measurements](horizon.json) · [Policy change](planner.patch)

On Z3 the new racer scored **675 with 0 crashes**, against **218 with 3 crashes**. Both notebooks scored 662 on T and 678 on V. [Watch the 33-second comparison](horizon.mp4)

Across 30 practice roads the new notebook scored **18,609** against **18,152**, adding up the best life on each road. Crashes went from **6 to 3**. Both scored **5,007** across the eight unopened roads, with 2 crashes apiece. I selected the camera-horizon notebook for the contest. [Qualification](qualification.json)

| Road | Previous best / crashes | New best / crashes |
| --- | ---: | ---: |
| Z3 | 218 / 3 | 675 / 0 |
| S | 648 / 0 | 648 / 0 |
| T | 662 / 0 | 662 / 0 |
| E | 691 / 0 | 691 / 0 |
| A | 161 / 0 | 161 / 0 |
| NEW1 | 662 / 0 | 662 / 0 |
| F | 669 / 0 | 669 / 0 |
| STOCK | 168 / 0 | 168 / 0 |
| W | 680 / 0 | 680 / 0 |
| X | 681 / 0 | 681 / 0 |
| O | 642 / 0 | 642 / 0 |
| P | 665 / 0 | 665 / 0 |
| Q | 672 / 0 | 672 / 0 |
| R | 682 / 0 | 682 / 0 |
| U | 694 / 0 | 694 / 0 |
| V | 678 / 0 | 678 / 0 |
| Y | 679 / 0 | 679 / 0 |
| Z1 | 677 / 0 | 677 / 0 |
| Z2 | 685 / 0 | 685 / 0 |
| NEW2 | 698 / 0 | 698 / 0 |
| NEW3 | 441 / 1 | 441 / 1 |
| NEW4 | 692 / 0 | 692 / 0 |
| Unopened 1 (621853) | 682 / 0 | 682 / 0 |
| Unopened 2 (907657) | 670 / 0 | 670 / 0 |
| Unopened 3 (347982) | 679 / 0 | 679 / 0 |
| Unopened 4 (680443) | 259 / 2 | 259 / 2 |
| Unopened 5 (966190) | 682 / 0 | 682 / 0 |
| Unopened 6 (801991) | 670 / 0 | 670 / 0 |
| Unopened 7 (236778) | 693 / 0 | 693 / 0 |
| Unopened 8 (939749) | 672 / 0 | 672 / 0 |

Scores come from the pictured running HUD and crash cards. The refill and stock courses lasted 30 seconds and the other 28 lasted two minutes. Both entrants received every scheduled control in all 30 pairs on the first attempt. [22 familiar courses](familiar.json) · [Eight unopened courses](unseen.json)

The new collision price was used on **0 decisions across 0 of the eight unopened roads**. It was used on 3 decisions across 1 of the 22 familiar roads. On the previous release’s 12,278 saved decisions, the candidate changed six replies, all on Z3. [Unopened-road policy counts](unseen-coverage.json) · [Familiar-road policy counts](familiar-coverage.json) · [Original replies](replay.json)

On Z3 the new racer reproduced the previous 675-point rescue. On T and V it reproduced the selected racer. Each match covers all 599 controls and 2,396 native camera pictures. [Original races compared frame by frame](steering.json)

The other three stock games matched every control and picture, both notebook save layouts ran and the installed source passed 728 tests. [Stock and saves](stock-results.json) · [Notebook and source identities](package.json) · [All original race downloads](archives.json) · [Registered criteria](registration.md)

With Python 3.12, libjpeg, zstd, a C compiler and the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), run `python verify.py /tmp/sdcp-racing-horizon` from this directory with a new output path.
