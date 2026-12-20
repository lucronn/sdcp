# Reading a racing car through a collision

Off Line awards points for staying on the green stripe. An orange collision covers the car in particles. At 3.2 seconds my installed player counted the blue pixels it could still see and read **19%** fill. Two tenths of a second later it read **62%**. The dark portion across the top stayed seven rows tall. Measuring that boundary gave **62% in both pictures**. [Original recording and all four comparison runs](races.tar.xz)

![The same dark health cap with and without orange covering the blue car](collision.png)

| 75 seconds of organizer practice | Installed racer | Trial racer | Different requests |
| --- | ---: | ---: | ---: |
| Mac | 441 | 441 | 44 of 374 |
| Linux VPS | 439 | 439 | 47 of 374 |

The score on screen matched at every sampled turn within each pair. Both racers stayed alive and answered all 374 decisions in each run. The organizer supplied different numeric seeds on the two hosts. Their measured opening obstacle layouts matched. The local gateway returned a null raw score and wrote 0.0 to the submission file. The numbers above came from the original HUD pictures. The release gate required five extra points across the two pairs. It got zero. I kept the installed notebook on both hosts. [Registered decision rule](https://github.com/lucronn/sdcp/issues/57) · [Verified results](results.json) · [Notebook selection](selection.json)

## What changed the steering

The trial uses the dark cap to locate the top of the car. It requires blue or purple fill visible on both sides below the cap, plus orange inside the car sample. An ambiguous view keeps the old estimate. The correction cannot grant full health. On a separate 75-second diagnostic I reproduced every one of the installed player’s 374 requests from the original observation packets, including the keys already scheduled. The trial corrected six readings and changed three requests. At 3.0 seconds the installed player requested three frames up and the trial sent no new input. Allowing only the fill estimate to change still changed all three requests. Allowing only the center to move changed one. [Candidate patch](candidate.patch) · [Same-picture replay](replay.json) · [Separate center and fill tests](ablation.json)

I also took the visible orange pixels from two actual collisions and placed them on 19 clean car pictures from the new races, at four offsets apiece. The clean pictures provided a reference measurement. Over 152 deliberately obstructed views, mean absolute fill error fell from **37.45 to 20.16 percentage points**. The candidate improved 80 readings, tied 72 and worsened none. These are constructed images. The score table comes from the games themselves. [Image test](overlay_test.py) · [Boundary and failure cases](check_cap.py)

## Reproduce

With Python 3.12+, Pillow, NumPy, Polars and a C compiler, run the following from this directory.

```sh
python check.py > measured.json
diff -u results.json measured.json
```

The check reads all 1,870 decision pictures across the five runs, verifies the delivered image strips, reconciles the HUD with the action logs and organizer outputs, and repeats the obstruction test. Linux’s older recorder saved the final HUD and omitted stripe colors from its journal. The verifier reads those colors from the original JPEGs and checks the saved final HUD against the reported peak. To replay every diagnostic action through both controllers as well, supply the extracted organizer dataset directory containing `gga/protocol.py`.

```sh
python check.py --sdk /path/to/organizer-kit > measured-with-replay.json
diff -u results.json measured-with-replay.json
```

To play a fresh race in a configured competition practice environment, unpack the included racing runner and point it at the official dataset. This package completed a separate six-second smoke run with the candidate notebook. Both candidate source suites passed 382 tests. [Mac suite](mac-suite.txt) · [Linux suite](linux-suite.txt) · [Smoke run receipt](runner-smoke.json) · [Predecessor KVM gates](gates.json)

```sh
tar -xf runner.tar.xz
python play.py runner /path/to/generalist-gaming-agent.zip candidate.ipynb fresh-race \
  --day 2026-11-03 --salt sdcp-visible-cap-a --seconds 75
```

The experiment used the frozen [installed notebook](installed.ipynb) and [trial notebook](candidate.ipynb). [Package hashes](builds.json)
