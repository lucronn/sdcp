# Keep the wider escape below half health

An earlier trial limited the time a wider turn could spend away from the green scoring stripe. It gained 136 points on one road and lost 180 on another. Both decisions cost three of four stripe ticks. The car's visible health was 83% on the first road and 38% on the second. This pilot tests a driver that enforces the cap only above half health. The rest of the first-crash driver still decides whether the wider escape qualifies. [Previous 24-road comparison](../cap-stripe-time/) · [Participant change](planner.patch)

## The wider turn bought 3.35 seconds

On one road, staying on the green scoring stripe raised the car’s best score from **260 to 396**. On another, it took a wider turn at **38% health**. By 75.8 seconds it had **92% health** and stayed on the stripe. Eight seconds later it crashed again. Its best score was **237**. The current driver took the wider turn and scored **417**.

Compared with the earlier trial on that road, the second crash moved from 80.70 to 84.05 seconds. The car scored 233 on that life, up from 213. Its first life still held the best score of 237.

Across the four roads, the contest download scored **1,580** with **6 crashes**. The pilot scored **1,536** with **6 crashes**. Each total adds up the best life on each road.

Each cell gives the best score in one life followed by crashes during the two minutes. The middle column comes from the earlier 24-road experiment. Both experiments reproduced the contest download’s scores on all four roads.

| Road | Contest download | Always cap | Use health |
| --- | ---: | ---: | ---: |
| 231277 | 260 / 2 | 396 / 1 | 396 / 1 |
| 140916 | 417 / 1 | 237 / 2 | 237 / 2 |
| 669952 | 657 / 1 | 657 / 1 | 657 / 1 |
| 501688 | 246 / 2 | 249 / 2 | 246 / 2 |

The pilot allowed the wider line 2 times at or below half health and declined it 4 times above half health when it would cost more than half the next steering interval. Each driver answered all 2,396 decisions and received all 9,584 camera frames. The checker reproduced every pilot decision from the archived game pictures.

The other two roads tied. I kept the current contest download. All four roads were familiar. The next test is whether the distance to the next visible obstacle distinguishes the turn where staying on the stripe helped from the one where it cost 180 points.

[Watch both decisions](health-escape.mp4) · [Measurements and pictured health](results.json) · [Scorecard crops](scorecards.png) · [Archive checksums](archives.json) · [Original races and pilot notebook](https://github.com/lucronn/sdcp/releases/tag/racing-half-health-pilot)

## Registered four-road pilot

Freeze the selected notebook and pilot before play. Give both two minutes on 231277, 140916, 669952 and 501688, alternating start order. Require a photographed best life of at least 374 and at most one crash on 231277, and at least the selected points with no additional crashes on each other road. Require 599 accepted decisions and 2,396 camera frames for every run, matching through the first scorecard. Retain clock misses and allow one paired repeat per road. Count the turns at which low health actually kept a wider escape. These four roads were used during development. A successful result qualifies the candidate for a separate test on fresh roads. [Roads](courses.json) · [Frozen notebooks](builds.json)

## Reproduce the pilot

In this directory use Python 3.12 with Pillow, NumPy, Polars and zstd available. Point the command at the directory containing the public organizer’s `gga` package. It checks the archive hashes and recalculates the scores, crashes and steering choices from the original cameras.

```sh
gh release download racing-half-health-pilot --repo lucronn/sdcp --dir /tmp/half-health-inputs
mkdir /tmp/half-health-player
tar -xzf /tmp/half-health-inputs/practice-source.tar.gz -C /tmp/half-health-player
python results.py /tmp/half-health-races /tmp/half-health-player /path/to/organizer-kit --restore /tmp/half-health-inputs
```
