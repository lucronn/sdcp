# Can the extra tick reach a refill?

On the original road, the previous driver turned right where the selected car turned left. The game picture showed a refill eight sideways steps from the car. On two other roads the extra time changed the driver's move, but a straight drive reached an empty patch. [Earlier races](../one-extra-detour-tick/) · [Candidate patch](planner.patch)

The candidate gives an extra 50 ms only to a column where a straight sideways drive at the car’s current height reaches a pictured refill without touching a pictured obstacle. The ordinary budget and pickup value still apply everywhere else. [Frozen notebooks](builds.json)

The packaged player reproduced all 599 decisions in each of the three named camera histories. The full historical replays used the candidate’s own planner on the original frames. [Three recorded prefixes](prefixes.json) · [Reproduce them](prefixes.py)

## Live results

On the road where the selected driver scored 635 and crashed five times, the new driver scored **670 without crashing**. At 19.8 seconds it saw a refill eight sideways steps away and turned right. [Watch the turn](straight-refill.mp4) · [Reconstruct the visible paths](geometry.json)

The previous experiment scored 674 on one road and 598 on another. Requiring a clear path to a visible refill brought them back to **680 with no crashes** and **612 with one crash**. The three new races matched all 1,797 moves and 7,188 pictures in their respective earlier recordings. On Mac both drivers scored 666 without crashing. [Compare all three original cameras](matched-finishes.json) · [Mac scores](mac.json)

On eight previously unseen roads both drivers made the same **4,792 moves**, received the same **19,168 pictures** and scored **5,479 points** each. On the new roads the driver checked a possible extra sideways step on 271 decisions. None had a refill on arrival. I kept the current contest notebook. The candidate needs to improve at least one previously unseen road to qualify. [Race scores and selection checks](measurements.json) · [Download original recordings](https://github.com/lucronn/sdcp/releases/tag/racing-straight-refill)

| Road | Selected points / crashes | Refill-aware points / crashes | Different moves | Refill decisions |
| --- | ---: | ---: | ---: | ---: |
| 523103 | 635 / 5 | 670 / 0 | 313 | 2 |
| 259721 | 680 / 0 | 680 / 0 | 0 | 0 |
| 755696 | 612 / 1 | 612 / 1 | 0 | 0 |
| 669952 | 687 / 1 | 687 / 1 | 0 | 0 |
| 924482 | 668 / 0 | 668 / 0 | 0 | 0 |
| 426315 | 686 / 1 | 686 / 1 | 0 | 0 |
| 368648 | 692 / 0 | 692 / 0 | 0 | 0 |
| 533762 | 702 / 1 | 702 / 1 | 0 | 0 |
| 296163 | 695 / 0 | 695 / 0 | 0 | 0 |
| 616853 | 693 / 0 | 693 / 0 | 0 | 0 |
| 823593 | 667 / 2 | 667 / 2 | 0 | 0 |
| 943663 | 676 / 0 | 676 / 0 | 0 | 0 |

Each racer answered 599 times in two minutes. The eight new opening layouts differed from 235 previously recorded layouts. A refill decision counts when a straight path passes the collision and arrival checks, whether or not the final steering changes. A race total includes the score on each pictured crash card and the last score on the dashboard. [Printed scores](scorecards.png) · [Replay the live replies](refill_results.py)

## Registered comparison

First compare the packaged entrant against all 599 replies in each of three original recordings. It must follow the crash-free 670-point Ubuntu trial and the selected 680- and 612-point drivers for their complete routes. If a history diverges, run fresh native diagnostics on the original target and each failed course and report the actual outcome. If all three match, test the target on Mac in reversed entrant order and use Ubuntu to race the four registered references and eight previously unseen seeds. Each pair must preserve all 599 replies and 2,396 original pictures. Retain the first attempt and allow one paired repeat for an incomplete clock. [Roads and entrant order](courses.json)

Protect the clean 680-point reference, total points, best life and crash count on the other courses. On the original target require the autonomous right turn at 19.8 seconds and at least 665 points without crashing. A fresh road must improve on actual changed steering before the four standard games and notebook save checks can qualify this candidate for selection.

## Reproduce

Use Python 3.12 with the [practice requirements](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), libjpeg, a C compiler, FFmpeg and zstd. From this directory, fetch the exact source and both sets of recordings.

```sh
work=/tmp/sdcp-straight-refill
mkdir -p "$work/current" "$work/previous"
python ../../submission-output/public-roster/hosted-linux/prepare.py "$work/stage" --release-file release.json
gh release download maze-reader-before-play -R lucronn/sdcp -p practice-source.tar.gz --dir "$work"
gh release download racing-one-extra-detour-tick -R lucronn/sdcp -p corner2.tar.zst -p width06.tar.zst -p extraTick3.tar.zst --dir "$work/previous"
gh release download racing-straight-refill -R lucronn/sdcp -p '*.tar.zst' --dir "$work/current"
python geometry.py "$work/previous" "$work/practice-source.tar.gz" "$work/stage/kit"
python prefixes.py "$work/previous" "$work/practice-source.tar.gz" "$work/stage/kit"
python ../one-more-outward-tick/scorecards.py "$work/current" --study .
python refill_results.py "$work/current" "$work/practice-source.tar.gz" "$work/stage/kit"
python ../fractional-car-health/mac_results.py "$work/current" "$work/practice-source.tar.gz" "$work/stage/kit" --study .
python matched_finishes.py "$work/current" "$work/previous"
python replay.py "$work/current" "$work/previous" "$work/replay.mp4"
```
