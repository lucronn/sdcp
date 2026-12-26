# When the hexagon can turn again

A green block approaches from the lower left. The player needs two left turns to meet it. The released notebook waits 0.6 seconds between arrows. The trial checks whether the first turn has landed. On the June board it sent the second arrow at **36.8 seconds** and finished the turn on camera at **37.15**. The release sent its arrow at **37.0** and finished at **37.35**. [Watch the 33-second comparison](../../../media/practice-demos/hextris-confirmed-rotation/turning-sooner.mp4) · [Two pictures for each landing](landings.json)

The player reads the six stacks on the hexagon and the approaching block. It continues early only when the organizer acknowledged the first arrow, two consecutive pictures show the stacks rotated one side, and the incoming block still needs the same next turn. It keeps its usual wait when those checks fail. All six native helpers compiled and the installed trial passed 921 tests. [Participant change](planner.patch) · [Failure cases](test_confirm_rotation.py) · [Package receipt](package.json)

## Four boards on Ubuntu

These are the scores visible in the final pictures at 119.8 seconds. Each independent game ran for 120 seconds and delivered all 599 replies and 2,396 pictures. Each pair had the same seed and opening image. Both installed players reproduced every recorded decision. Hextris supplied an empty organizer score and the practice submission recorded zero in all eight games. [Eight final screens](scorecards.png) · [Moves, clocks and pictured scores](results.json) · [Original games](https://github.com/lucronn/sdcp/actions/runs/51922795824)

| Board | Released | Trial | Difference | Early second arrows |
| --- | ---: | ---: | ---: | ---: |
| June, development | 151 | 1,501 | +1,350 | 9 |
| January, new | 1,411 | 1,411 | 0 | 7 |
| February, new | 966 | 966 | 0 | 11 |
| March, new | 1,998 | 2,454 | +456 | 13 |

On June the release reached Game Over. The trial was still playing at the time limit. On the three fresh boards the total rose from **4,375 to 4,831**. January had 20 different decisions and February had 32, but both games ended on exactly the same pixels as their respective controls. I registered a requirement for two fresh wins, a higher total and no fresh loss. One fresh win keeps this notebook experimental. [Registered thresholds](registration.md) · [Download the experimental notebook and raw cameras](https://github.com/lucronn/sdcp/releases/tag/hextris-confirmed-rotation)

January gives a concrete example of a tie. Both players sent the same 92 arrows in the same order. The trial sent seven arrows 0.2 seconds earlier and three more 0.4 seconds earlier. On June the first 59 arrow directions matched. At 80.0 seconds the release went left and the trial went right. [Arrow sequence comparison](results.json)

## How early was the result visible?

At the first different decision on each board, both notebooks saw the same JPEG. In all four pairs, two consecutive pictures showed the second turn complete **0.20 seconds sooner** with the trial. The table gives the time of the second confirming picture. Both pictures had to show the expected orientation and the same approaching piece. [Frame numbers, picture hashes and receipts](landings.json) · [Measurement code](landings.py)

| Board | Released | Trial |
| --- | ---: | ---: |
| June | 37.35 s | 37.15 s |
| January | 67.15 s | 66.95 s |
| February | 16.95 s | 16.75 s |
| March | 11.55 s | 11.35 s |

On a separate Mac replay, the first changed decision used **1.765 ms** of player CPU to confirm and turn, compared with **0.434 ms** to wait. Across the same first 184 decisions, the average was **0.667 vs 0.658 ms** per decision, taking the median across eight runs per notebook with alternating order. These measurements cover the participant's decision function. [Raw CPU samples](decision-cost.json) · [Timing method](decision_cost.py) · [Original archived June replay](original.json)

## Reproduce the comparison

With Python 3.12, the repository's hosted practice dependencies, a C compiler, libjpeg and zstd installed, run the command below from the repository root. Give it a new output directory. It downloads the pinned organizer files, rebuilds the two notebooks, restores the June development camera and all four original pairs, and checks the decisions, visible second turns and scores.

```sh
python benchmarks/rotating-hexagon/confirmed-rotation/reproduce.py /tmp/hextris-confirmed-rotation
```

Hextris was created by Logan Engstrom, Garrett Finucane, Noah Moroze and Michael Yang. [Game revision](https://github.com/Hextris/hextris/tree/3f4847dc8fd7dab3d1c87e6324b9159d92fbd396) · [Archive sizes and hashes](archives.json) · [Project issue](https://github.com/lucronn/sdcp/issues/258)
