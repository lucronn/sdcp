# Reading a nearby dig

`nearby-cave-dig` is the selected practice notebook. The timing tables compare it with the previously selected `confirmed-flight-retry` release and the later, experimental purchase reader. [Download the notebook](https://github.com/lucronn/sdcp/releases/download/nearby-cave-dig/sdcp-contest.ipynb) · [Selection record](selection.json)

The player measures the distance between its last confirmed excavation and the current block. Within three block widths, it keeps board rows while checking the dig. Beyond that distance it reads only the requested evidence first. Either path can still use the board if the dig completes. The distance selects the JPEG read. The same inventory, target and notice decide what happened. [Frozen rule](protocol.md) · [Reader patch](reader.patch) · [Watch 23 actual checks](https://lucronn.github.io/sdcp/#replay-8ce9a7388d5e510f)

| Mac 90-second recording | Eligible digs | Old → trial decoder calls on those digs | Decision CPU saved vs. selected | Decision CPU saved vs. purchase experiment |
| --- | ---: | ---: | ---: | ---: |
| July | 63 | 76 → 64 | 5.69% | 2.49% |
| November | 74 | 84 → 74 | 5.25% | 2.17% |
| August, independent check | 65 | 73 → 67 | 2.44% | −0.04% |

The comparison checked the current target, notice and inventory against a full normalized picture on all 202 eligible digs. Every requested board and all 1,347 moves matched the original recordings. Both registered Mac timing maps passed. The August median was effectively tied with the purchase experiment. All 994 installed tests passed. [All paired clocks, boards and crops](mac-comparison.json) · [Installed suite](mac-tests.txt) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52034708259)

In two full ten-minute recordings, 863 dig checks took **1,029 JPEG reads with the selected player and 899 with the trial**. The 5,998 recorded controls, all 330,960 positions on requested boards and the three requested crops at every dig check matched. Both notebooks ran in their own process with their installed native helpers. [Full-game counts](long-digs.json) · [Replay check](long_digs.py)

On a new 30-second Mac game, each notebook excavated 11 blocks, bought one building and stayed in battle for at least 29 seconds. All 596 camera frames and 149 moves matched. The organizer confirmed all 148 prior inputs. One acknowledgment landed on a different frame. It wrote 0.0 and supplied no raw score. [March 4 game](mac-march.json)

Kaggle saved the notebook privately with internet and accelerators off. All 28 source cells matched, and all seven hosted x86-64 helpers had the same bytes as the selected release’s compiled helpers. On Mac, the returned notebook then drove the four public starters for 30 seconds each on a fresh practice date. The selected notebook received exactly the same organizer requests and returned the same controls on all **596 decisions**. All 592 available input receipts confirmed success. The practice display showed 168 racing points, 35 maze points, at least 29 seconds of cave battle and $540 of in-game flight earnings. The organizer supplied no raw scores and wrote four 0.0 rows. [Private save verification](kaggle/hosted.json) · [Compiled helper digests](kaggle/helpers.json) · [Starter results](kaggle/starters.json)

The Ubuntu run passed all 994 installed tests. On the two registered timing maps, the new player beat the previous release in all eight pairs. The table gives the median reduction in CPU time across complete decisions. The August recording was reserved to check that decisions stayed the same. On that recording the new player beat the previous release on both hosts, and the earlier purchase experiment used slightly less CPU. [Ubuntu measurements](ubuntu-comparison.json) · [Ubuntu suite](ubuntu-tests.txt) · [Qualification on both hosts](qualification.json)

| Ubuntu recording | CPU saved vs. previous release | CPU saved vs. purchase experiment | Previous → new p95 decision CPU |
| --- | ---: | ---: | ---: |
| July | 7.06% | 1.64% | 4.53 → 3.13 ms |
| November | 7.39% | 1.83% | 5.09 → 3.18 ms |
| August, independent check | 6.32% | −0.58% | 3.75 → 3.16 ms |

The two fresh March games on Ubuntu produced the same 596 pictures, 149 moves, 11 excavations and one building purchase. All 148 prior actions were acknowledged, with 144 on the same frame. This comparison qualified the three-block reader for the practice download. Kaggle verification used a private notebook save. [Ubuntu game](ubuntu-march.json) · [Release files and digests](archives.json)

## Reproduce the comparison

From the public checkout, install the [organizer dependencies](../../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), Chromium, libjpeg, a C compiler and Zstandard. The native run verifies all package digests, builds all seven helpers, restores the July, November and August cameras, times the three notebooks and plays the March game twice.

```sh
python benchmarks/cavebots/sampled-block-votes/native.py /tmp/nearby-cave --nearby
```

Extract either March camera archive into an empty directory. The checker reserializes each organizer request, verifies each original JPEG against its digest, then compares the inputs, acknowledgments and score files. To reproduce the full ten-minute checks, supply the two trial archives from the [August and November games](https://github.com/lucronn/sdcp/releases/tag/mine-scouting-full-games).

```sh
study=benchmarks/cavebots/sampled-block-votes/dig-rows/nearby
python "$study/qualification.py" "$study"
python "$study/march.py" EXTRACTED_DIRECTORY /tmp/nearby-cave/base/kit
python "$study/long_digs.py" /tmp/nearby-cave/base/source /tmp/nearby-cave/trial/installed \
  /tmp/nearby-cave/base/kit AUGUST_RECORDING NOVEMBER_RECORDING
```
