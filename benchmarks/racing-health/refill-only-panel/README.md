# Can the racer ignore tiny refill patches?

On road 242189 a driver that ignored small blue patches finished cleanly at 655, one point ahead of its unfiltered control. Removing small orange obstacle patches caused a crash on that road. This follow-up freezes the refill-only driver and races the remaining seven familiar courses. [Four-way native comparison](../stable-racing-edges/split-results.json) · [Public test plan](https://github.com/lucronn/sdcp/issues/179)

Use the original [two notebook identities](../stable-racing-edges/refills/builds.json), [refill-only change](../stable-racing-edges/refills/planner.patch) and [eight-road schedule](../stable-racing-edges/courses.json). Carry in the original 242189 paired recording from the [earlier release](https://github.com/lucronn/sdcp/releases/tag/racing-stable-edges). Drive both notebooks for two minutes on each remaining road. A complete pair needs 599 matched replies and 2,396 camera frames per car. Keep every original and allow one repeat per incomplete pair. Sum each car’s best life on each complete road, count crashes and report the first steering difference. Compare the result on 601194 with the two earlier 672-point drives and the combined filter’s 668. Apply the existing contest download criteria after the full panel.

## What the eight roads showed

Across eight two-minute roads, the unfiltered driver scored **5,286 with no crashes**. The refill filter scored **4,989 with one crash**, winning one road and losing seven. I counted the best life on each road and kept the current contest download. [Watch the replay](six-blue-pixels.mp4#t=0.1)

| Road | Unfiltered | Refills only | Crashes (old / new) | First different steering | Both filters, earlier run |
| --- | ---: | ---: | ---: | ---: | ---: |
| 242189 | 654 | 655 | 0 / 0 | 22.40 s | 547 |
| 736006 | 651 | 650 | 0 / 0 | 4.40 s | 650 |
| 165184 | 668 | 663 | 0 / 0 | 6.60 s | 663 |
| 230145 | 664 | 663 | 0 / 0 | 15.60 s | 664 |
| 341528 | 674 | 663 | 0 / 0 | 17.40 s | 652 |
| 680897 | 655 | 644 | 0 / 0 | 4.40 s | 644 |
| 820648 | 648 | 390 | 0 / 1 | 7.80 s | 390 |
| 601194 | 672 | 661 | 0 / 0 | 5.00 s | 668 |

The unfiltered driver scored 672 on road 601194 for the third time. The refill-only driver first changed its steering at five seconds and finished at 661. The earlier filter for both refills and obstacles scored 668. One paired repeat was needed on 680897. Each original and repeat is archived. The verifier rebuilds both frozen notebooks, checks 102 organizer files and replays the controls and cameras for both sides. The organizer practice gateway saved zero and returned no raw score. The table uses the visible HUD and crash cards. [Measurements](results.json) · [Archive identities](archives.json) · [Crash scorecards](crash-scores.png)

The refill-only car fell below the selected contest driver’s earlier clean result or crashed on 736006, 230145, 341528, 601194.

## What caused the crash on road 820648?

On 820648, filtering only refills repeated the combined filter’s 390-point crash at 71.1 seconds. The two notebooks differed on only 1 of 599 replies across the whole race. The obstacle-only car finished cleanly at 648. [Four-way crash comparison](crash-comparison.json) · [Additional native capture](crash-archives.json)

| Road 820648 | First life | Best life | Crashes |
| --- | ---: | ---: | ---: |
| Unfiltered | 648 | 648 | 0 |
| Refills only | 390 | 390 | 1 |
| Obstacles only | 648 | 648 | 0 |
| Both filters | 390 | 390 | 1 |

[Speed test on the selected notebook](https://github.com/lucronn/sdcp/issues/180).

## Which blue pixels changed the move?

At 22.4 seconds on road 242189, I replayed the same decision on both game cameras. Removing six blue pixels changed the car’s first move from waiting to tapping up. Putting just those six back restored the wait. The refill-only car finished at 655, one point ahead of its control.

On all eight roads, the two cars were looking at the same picture when they first steered differently. I replayed that moment with each car’s earlier moves held fixed. On six roads, removing only detached blue marks reproduced the filtered move for both cars. Trimming the edges of larger blue patches did that on one road. On two roads I could switch the move back and forth by changing a single group of pixels. The test removes or restores each connected group on a copy of the participant’s decision state. Each patch uses eight-neighbor connectivity in the planner’s refill mask after the car area is cleared. [Both camera histories and individual patches](first-turns.json) · [Decision replay](first_turns.py)

## Reproduce the measurements

From this directory, use Python 3.12 with the practice dependencies, a C compiler with libjpeg, GitHub CLI, zstd and patch. The prior native control and the archived seven-road follow-up are separate downloads. The organizer kit staging command verifies its input files.

```sh
mkdir -p /tmp/refill-panel/{new,earlier,base,scratch}
gh release download racing-refill-only-panel --repo lucronn/sdcp --pattern '*.tar.zst' --dir /tmp/refill-panel/new
gh release download racing-stable-edges --repo lucronn/sdcp --pattern refills-held1.tar.zst --pattern refills-notebook.ipynb --pattern obstacles-notebook.ipynb --pattern repeat-held7.tar.zst --dir /tmp/refill-panel/earlier
gh release download racing-shorter-sideways --repo lucronn/sdcp --pattern practice-source.tar.gz --dir /tmp/refill-panel/base
python ../../submission-output/public-roster/hosted-linux/prepare.py /tmp/refill-panel/stage --release-file ../stable-racing-edges/refills/release.json
python verify_panel.py /tmp/refill-panel/new /tmp/refill-panel/earlier /tmp/refill-panel/base/practice-source.tar.gz /tmp/refill-panel/stage/kit /tmp/refill-panel/scratch
python verify_crash.py /tmp/refill-panel/new /tmp/refill-panel/earlier /tmp/refill-panel/base/practice-source.tar.gz /tmp/refill-panel/stage/kit /tmp/refill-panel/scratch
```

The verifier checks [the original frozen notebook identities](../stable-racing-edges/refills/builds.json), [every archive checksum](archives.json), and the [same camera patch tests](first-turns.json) used for the replay. Each race pair is extracted into a temporary directory and removed after checking.
