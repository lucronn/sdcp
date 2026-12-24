# Read the partial row in the racing car

On the same road the selected car turned left on Ubuntu and right on Mac. Eleven pixels in its health indicator accounted for the difference. Giving Ubuntu the right turn once let it finish at 670 without a crash. [Prior experiment](../break-the-five-crash-loop/first-turn/)

This contestant measures the visible dark and blue endpoints of each of eleven columns across the car. A partly blue pixel counts for the proportion it shows. The change applies inside a located, partly filled car. A missing endpoint, an orange obstruction or the edge of the picture keeps the existing reading. The ordinary planner chooses every move. [Notebook change](planner.patch)

## Live results

On the original road, Ubuntu previously turned left where the Mac turned right. The full fractional reader made the same first 171 moves on both machines. Across 599 moves their disagreements fell from 313 to 41. Both cars crashed five times at the same game clocks and scored 618 across all six lives. The selected Mac driver scored 666 without a crash. The selected Ubuntu driver scored 635 across six lives. [Mac and Ubuntu camera comparison](mac.json) · [Mac scorecards](mac-scorecards.png) · [Watch both drivers](health-reader.mp4)

The first changed live move came at **15.40 seconds**, 4.40 seconds before the disputed turn in the earlier study. Replaying the same camera, changing just the pickup value switched the decision at 15.40. At 19.80 on the selected Ubuntu trajectory, the reading increased the permitted detour from 15 ticks to 16. That extra 50 ms changed the selected turn from left to right even with the old pickup value. The two calculations use the same visible health indicator. [Both recorded cost swaps](price-and-range.json) · [First changed moves](measurements.json)

Using the new reading only to set the length of a detour gave **639 points and 5 crashes**. Using it only to value a pickup gave **618 points and 5 crashes**. The pickup-only car reproduced all 599 moves from the full-reader run. The detour-only car first changed its plan at 19.40 seconds and crashed 50 ms later than the selected driver on each of its five completed lives. [Detour-only race](../fractional-detour-budget/measurements.json) · [Pickup-only race](../fractional-pickup-value/measurements.json)

On eight new roads the full reader earned **5,382 points**, one more than the selected driver. Four scores rose, two fell and two tied. On the clean reference, the selected driver earned 680 in one life. The trial crashed once, earned 685 across both lives, and peaked at 499 in its best life. I kept the selected contest notebook. [Every Ubuntu race](measurements.json) · [Printed scores](scorecards.png)

| Road | Selected total / crashes / best life | Full reader total / crashes / best life |
| --- | ---: | ---: |
| 523103 | 635 / 5 / 114 | 618 / 5 / 113 |
| 210092 | 647 / 4 / 434 | 667 / 1 / 611 |
| 259721 | 680 / 0 / 680 | 685 / 1 / 499 |
| 948606 | 647 / 0 / 647 | 648 / 1 / 329 |
| 821686 | 685 / 0 / 685 | 686 / 0 / 686 |
| 641721 | 676 / 0 / 676 | 679 / 0 / 679 |
| 410726 | 678 / 0 / 678 | 676 / 0 / 676 |
| 940529 | 677 / 1 / 509 | 680 / 0 / 680 |
| 261253 | 683 / 0 / 683 | 683 / 0 / 683 |
| 827733 | 673 / 1 / 665 | 673 / 1 / 653 |
| 561176 | 662 / 0 / 662 | 657 / 0 / 657 |

Printed crash scores were checked against independent crops. Total points sum the finished lives and the last visible score. A tied total can hide a new crash. Replaying the components separately on the eight original fresh-road cameras, the detour-only notebook matched all 4,792 original moves. The pickup-only notebook changed a move on every road. Each replay stops at its first different move or the end of the race. [Detour prefixes](../fractional-detour-budget/camera-prefixes.json) · [Pickup prefixes](../fractional-pickup-value/camera-prefixes.json)

Each chosen Ubuntu pair passed with 599 replies and 2,396 pictures per contestant. Steering changed on all eight new roads. On every fresh road, restoring the selected pickup value on the first disputed image restored the selected move. The eight opening layouts were distinct from 211 previously recorded layouts. [Original camera archives](https://github.com/lucronn/sdcp/releases/tag/racing-fractional-health)

## Registered road test

Run both notebooks for two minutes on road 523103, the four-crash road 210092, the 680-point clean reference 259721, and eight new roads. Alternate which notebook goes first. Repeat the target on Apple Silicon in reverse order. Compare native camera frames, actual replies, printed crash scores and total points across lives. Keep any incomplete pair and allow one paired repeat. A comparable Ubuntu race has all 599 replies and 2,396 pictures, with identical inputs until the changed move takes effect. [Roads](courses.json) · [Frozen notebooks](builds.json)

Require fewer crashes and higher total points on the target, no loss in best life or total and no extra crashes on each other road, and 680 with zero crashes on the clean reference. Require a higher best life or total, or fewer crashes, on at least one distinct new road. A passing candidate must also pass the four standard practice games and both notebook save layouts before selection.

## Reproduce the race measurements

Run from this study directory with Python 3.12, the [practice Python dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C compiler, libjpeg, zstd and FFmpeg.

```sh
mkdir -p /tmp/fractional-health/archives
python ../../submission-output/public-roster/hosted-linux/prepare.py /tmp/fractional-health/stage --release-file release.json
gh release download maze-reader-before-play -R lucronn/sdcp -p practice-source.tar.gz --dir /tmp/fractional-health
gh release download racing-fractional-health -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/fractional-health/archives
python ../one-more-outward-tick/scorecards.py /tmp/fractional-health/archives --study .
python road_results.py /tmp/fractional-health/archives /tmp/fractional-health/practice-source.tar.gz /tmp/fractional-health/stage/kit
python mac_results.py /tmp/fractional-health/archives /tmp/fractional-health/practice-source.tar.gz /tmp/fractional-health/stage/kit
python price_and_range.py /tmp/fractional-health/archives /tmp/fractional-health/practice-source.tar.gz /tmp/fractional-health/stage/kit
python component_results.py detour-budget /tmp/fractional-health/archives /tmp/fractional-health/practice-source.tar.gz /tmp/fractional-health/stage/kit
python component_results.py pickup-value /tmp/fractional-health/archives /tmp/fractional-health/practice-source.tar.gz /tmp/fractional-health/stage/kit
python component_cameras.py detour-budget /tmp/fractional-health/archives /tmp/fractional-health/practice-source.tar.gz /tmp/fractional-health/stage/kit
python component_cameras.py pickup-value /tmp/fractional-health/archives /tmp/fractional-health/practice-source.tar.gz /tmp/fractional-health/stage/kit
python replay.py /tmp/fractional-health/archives /tmp/fractional-health/replay.mp4
```

The Mac archive keeps one copy of each additional original JPEG. Its manifest names the Ubuntu archive used for any shared photographs. The verifier reconstructs the two camera streams, replays both notebooks and checks the original controls and scores.
