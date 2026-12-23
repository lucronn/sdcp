# One or two sideways ticks on two clean roads

The previous camera driver moved sideways three times in a row. It lost 22 points on practice road 736006 and ten on 341528. I am testing how much of that movement the car needed. One tick is 0.05 seconds. At the same starting picture, one variant keeps the first sideways tick and another keeps the first two. The ordinary notebook chooses every following move. Each road also gets a fresh run with the selected driver. [Previous races](../sideways-before-up/) · [Registered experiment](https://github.com/lucronn/sdcp/issues/177)

For each complete two-minute race, check all 599 decisions, 2,396 pictures, accepted keys, first clear gauge readings, score two seconds later, crashes and best score. Keep every first run. An incomplete clock gets one repeat. If a shorter turn beats the three-tick score on either road without crashing, test the cap with the higher combined score in a portable notebook on all eight roads. Break ties by fewer crashes, then by the shorter cap. Both earlier rescued runs must still match.

## Two measured turns

| Practice road | Selected driver | One sideways tick | Two ticks | Three ticks |
| --- | ---: | ---: | ---: | ---: |
| 736006 | 665 | 659 | 651 | 643 |
| 341528 | 678 | 563 | 674 | 668 |

Each score is the best life in a two-minute native Ubuntu race. Each variant made exactly one different steering decision relative to the selected driver on its own camera. Both new controls matched their earlier 599 replies and 2,396 pictures. These are numbers read from the game. The practice gateway returned null and saved zero. [Watch all three turn lengths](short-turns.mp4#t=0.1) · [Every measured result](results.json)

On road 341528, the 0.05-second turn led to a crash at 18.40 seconds with 88 points. The driver reached 563 on its next life. The 0.10-second turn finished cleanly at 674 and went on to the eight-road test. [Pictured scorecard](scorecards.png) · [Eight-road comparison](../shorter-sideways-driver/)

## What the pictures showed

On road 736006, two seconds after the changed reply the selected driver showed 23 points. The one-, two- and three-tick cars showed 22, 21 and 21.

On road 341528, two seconds after the changed reply the selected driver showed 20 points. The one-, two- and three-tick cars showed 21, 19 and 20.

On both original pictures the full three-tick route had 20 projected clear ticks. The one- and two-tick routes had only seven on 736006 and six on 341528. Each tick lasts 0.05 seconds. The measurements include the first three consecutive unobstructed pictures of the gauges. [Route projections registered before the races](clearance.json) · [Gauges, controls and the score two seconds later](results.json)

All six original runs had complete clocks. [Six native practices](https://github.com/lucronn/sdcp/actions/runs/51461817868) · [Archive checksums](archives.json)

## Reproduce

Download this release, the preceding eight-road release, and the selected source archive. In the organizer practice environment run the following from this directory with a new output path.

```sh
python verify.py /path/to/new-assets /path/to/previous-assets /path/to/selected/practice-source.tar.gz /path/to/organizer-kit /tmp/short-turn-rebuild
```

[Selected source](https://github.com/lucronn/sdcp/releases/tag/racing-before-the-descent) · [Previous camera driver and races](https://github.com/lucronn/sdcp/releases/tag/racing-sideways-before-up)
