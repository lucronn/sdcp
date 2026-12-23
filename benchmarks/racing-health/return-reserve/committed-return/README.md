# When the car is already steering home

At 26.20 seconds on road T, the camera put the car at x = 140. Its queued keys would bring it to x = 128, back on the scoring stripe, before its next decision took effect. Changing one turn in each of two previous games produced two crash-free finishes, scoring 654 and 662. I tested whether the driver could recognize this situation on other roads. [Original four-way experiment](../t-switches.md)

Three drivers ran on the same six Linux practice roads. **Release** is the selected contest notebook. **Returning only** charges a detour for its trip home when the car is already steering back onto the stripe. **All other turns** applies that price only outside that situation. Each trial uses the pictured car, stripe and irrevocable steering. [Registered rules and seeds](registration.md) · [Frozen identities](builds.json)

On road T, the general drivers finished two minutes crash-free. Their scores of **654** and **662** matched the earlier experiments that switched drivers at a specific picture. Every one of the **599 steering replies and 2,396 camera pictures** matched its counterpart in each earlier race. The released driver crashed twice and scored **249** in its best life. [Watch the 32-second comparison](queued-return.mp4) · [Earlier experiments](../t-switches.md)

| Best score in one life / crashes | Released driver | Returning only | All other turns |
| --- | ---: | ---: | ---: |
| S | 585 / 1 | 585 / 1 | 537 / 1 |
| T | 249 / 2 | 654 / 0 | 662 / 0 |
| F | 660 / 0 | 660 / 0 | 669 / 0 |
| Standard | 168 / 0 | 168 / 0 | 168 / 0 |
| W, new | 667 / 0 | 667 / 0 | 680 / 0 |
| X, new | 677 / 0 | 677 / 0 | 681 / 0 |
| **Six best lives / crashes** | **3,006 / 3** | **3,411 / 1** | **3,397 / 1** |
| Points across every life | 3,435 | 3,473 | 3,481 |

All 9,432 scheduled decisions arrived. W and X used previously unplayed road layouts. Both trials passed the criteria on those roads, on F, on the standard course and on T. Both still crashed on S, so I kept the released notebook. On S, the second trial stretched its first life from 14.65 to 19.25 seconds and raised that life's score from 62 to 84. Its best life fell by 48 points. The next test will isolate which earlier steering choice could save that 84-point life. [Actual scoreboard pictures](best-scores.png) · [Printed crash scores](scorecards.png) · [Scores, clocks and steering differences](results.json) · [First-attempt race archives](archives.json)

Replaying nine previously recorded roads, the two trials accounted for all 53 changed decisions among 4,941 requests. Seven occurred during a committed return and 46 elsewhere. The two conditions were mutually exclusive on every recorded request. Each installed notebook passed the 714-test development suite, the 712-test packaged suite, three trip-budget tests and 49 checks around the stripe edges. [Change at each original frame](partition.json) · [Installed test results](installed-tests.txt)

## Reproduce the races

With Python 3.12, the [practice dependencies](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C compiler, libjpeg, patch and zstd installed, run the following command from this directory with a fresh output path. It downloads the photographed races, verifies the archive hashes, rebuilds all three entrants and compares their recorded controls and scores.

```sh
python verify_triplets.py /tmp/sdcp-committed-return
```
