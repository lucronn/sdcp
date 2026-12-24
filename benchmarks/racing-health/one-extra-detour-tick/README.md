# Let partial health pay for one more tick

The previous partial-row reader improved the original Ubuntu road by four points when used only to calculate detour length. It also withdrew two ticks of steering time on a picture just before the old five-crash loop. This driver keeps its ordinary allowance. If the pictured partial health can buy more time off the green stripe, it gets one additional 50 ms tick. Pickup prices still use the original measurement. [Prior result](../fractional-detour-budget/) · [Entrant patch](planner.patch)

## Live results

On the same two-minute Ubuntu road, the selected driver scored **635** and crashed five times. The new driver scored **670** without crashing. At 19.8 seconds a partly filled row in the health meter gave it 50 ms more to spend off the green stripe. It chose to turn right. [Watch the comparison](one-more-detour-tick.mp4) · [Actual turns and scores](measurements.json)

The new live driver reproduced all 599 moves and all 2,396 pictures from the earlier 670-point Ubuntu race where I had supplied the right turn once. On Mac both drivers finished with 666 points and no crashes. [Original-to-original comparisons](related-cameras.json) · [Mac races](mac.json)

On 15 of 16 new roads both drivers made the same moves. On the remaining road the candidate scored **598** to the selected driver’s **612** and crashed four times instead of once. Across all sixteen the total fell from **10,604 to 10,590**. The planner had the extra 50 ms available at least once on every new road, on 772 of 9,584 decisions in total. On another road the selected car finished with 680 points and no crashes. The candidate crashed at 39.05 seconds and scored 674 across two lives. I kept the current contest notebook. [Count eligible decisions](allowance-counts.json) · [Qualification checks](measurements.json) · [All original recordings](https://github.com/lucronn/sdcp/releases/tag/racing-one-extra-detour-tick)

On the losing new road the first different move came at 18.40 seconds. The selected car held Down for 200 ms. The candidate read 15.2% health and coasted for those four ticks. On the previously clean reference, the first difference came at 31.40 seconds, when the candidate started moving Up and the selected driver coasted. [Compare the recorded moves](one-more-detour-tick.mp4#t=38)

| Road | Selected total / crashes / best life | One extra tick total / crashes / best life | Different replies |
| --- | ---: | ---: | ---: |
| 523103 | 635 / 5 / 114 | 670 / 0 / 670 | 313 |
| 210092 | 647 / 4 / 434 | 647 / 4 / 434 | 0 |
| 259721 | 680 / 0 / 680 | 674 / 1 / 461 | 229 |
| 766806 | 670 / 0 / 670 | 670 / 0 / 670 | 0 |
| 585363 | 643 / 1 / 587 | 643 / 1 / 587 | 0 |
| 755696 | 612 / 1 / 434 | 598 / 4 / 178 | 373 |
| 719053 | 683 / 1 / 649 | 683 / 1 / 649 | 0 |
| 150083 | 684 / 0 / 684 | 684 / 0 / 684 | 0 |
| 657700 | 691 / 0 / 691 | 691 / 0 / 691 | 0 |
| 283324 | 641 / 1 / 376 | 641 / 1 / 376 | 0 |
| 887060 | 666 / 0 / 666 | 666 / 0 / 666 | 0 |
| 817079 | 647 / 1 / 455 | 647 / 1 / 455 | 0 |
| 335917 | 680 / 0 / 680 | 680 / 0 / 680 | 0 |
| 901002 | 692 / 0 / 692 | 692 / 0 / 692 | 0 |
| 770064 | 689 / 0 / 689 | 689 / 0 / 689 | 0 |
| 249205 | 672 / 0 / 672 | 672 / 0 / 672 | 0 |
| 859862 | 648 / 0 / 648 | 648 / 0 / 648 | 0 |
| 601336 | 631 / 2 / 242 | 631 / 2 / 242 | 0 |
| 787020 | 655 / 1 / 385 | 655 / 1 / 385 | 0 |

Each comparable Ubuntu entrant answered 599 requests and received 2,396 camera frames. The sixteen new openings were distinct from 219 previously recorded layouts. The total includes points from completed lives and the final visible score. [Printed crash scores](scorecards.png) · [Turn registered on the earlier cameras](prior-cameras.json)

After the races I replayed the candidate on its own camera feed and counted the decisions where its planner received an extra tick. Every reproduced reply had to match the keys the live candidate requested. [Reproduce the counts](allowance_counts.py)

## Registered live test

Run both notebooks for two minutes on the original five-crash road, the four-crash reference, the clean 680-point reference and sixteen new roads. Alternate which entrant plays first. Re-run the target on Apple Silicon with reversed order. Require all 599 replies and 2,396 pictures per entrant and check that the actual key changes on a common camera prefix. Retain incomplete pairs and permit one paired repeat. [Roads](courses.json) · [Build identities](builds.json)

On the target require the ordinary driver to turn right at 19.80 seconds and finish without crashing with at least 665 points. On the other roads require no reduction in best-life or total points and no additional crashes. Keep 680 points without a crash on the clean reference. Require a strict gain on at least one new road with changed steering before running the four standard games and both notebook save checks. [Earlier camera replays](prior-cameras.json)

## Reproduce the comparison

Use Python 3.12, the [organizer requirements](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C compiler, libjpeg, zstd and FFmpeg. Run from this directory.

```sh
mkdir -p /tmp/extra-detour/archives /tmp/extra-detour/prior
python ../../submission-output/public-roster/hosted-linux/prepare.py /tmp/extra-detour/stage --release-file release.json
gh release download maze-reader-before-play -R lucronn/sdcp -p practice-source.tar.gz --dir /tmp/extra-detour
gh release download racing-one-extra-detour-tick -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/extra-detour/archives
gh release download racing-shallow-escape -R lucronn/sdcp -p corner2.tar.zst -p mac-corner2-delta.tar.zst -p first-turn-mac-turn.tar.zst --dir /tmp/extra-detour/prior
python ../one-more-outward-tick/scorecards.py /tmp/extra-detour/archives --study .
python range_results.py /tmp/extra-detour/archives /tmp/extra-detour/practice-source.tar.gz /tmp/extra-detour/stage/kit
python allowance_counts.py /tmp/extra-detour/archives /tmp/extra-detour/practice-source.tar.gz /tmp/extra-detour/stage/kit
python ../fractional-car-health/mac_results.py /tmp/extra-detour/archives /tmp/extra-detour/practice-source.tar.gz /tmp/extra-detour/stage/kit --study .
python related_cameras.py /tmp/extra-detour/archives /tmp/extra-detour/prior /tmp/extra-detour/practice-source.tar.gz /tmp/extra-detour/stage/kit
python range_film.py /tmp/extra-detour/archives /tmp/extra-detour/replay.mp4
```

The race verifier rebuilds the two frozen notebooks, restores the original cameras and controls from the archives and replays each native participant. The previous-race check compares the new full recordings against a separate Ubuntu game where one turn was prescribed and the earlier Mac finish.
