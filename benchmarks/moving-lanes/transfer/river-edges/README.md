# Reading water at both edges of a lane

On the May Frogger course, logs covered most of the center of the final river lane. The earlier reader picked wood brown as the background color. It spent 232 turns just below that lane without finding a landing place. The revision checks both edges of the lane in two pictures. It requires some of the same color to be visible between the logs. [See the opening and the three landings](reading-the-water.mp4) · [Original third landing](third-frog-home.jpg)

| 90-second practice course | Earlier player | Revised player |
| --- | ---: | ---: |
| May | 0 of 5 bays | 3 of 5 at 12.0, 32.8 and 42.4 s |
| March reference | 4 of 5 bays | Same 4 of 5 |
| Unseen June course | 0 of 5 bays | 2 of 5 at 38.6 and 54.4 s |

Both May players received all 449 turns. The first changed decision was an upward hop at 10.0 seconds. Each arrival has an unbroken route through all eleven rows and a new frog on the bank. On the March reference the revision reproduced all 449 decisions and all 1,796 delivered pictures. The two additional tests bring the source suite to 641 passes. [May scorecard](edge-1-may-score.json) · [First different move on the archived pictures](edge-1-replay-may.json) · [Reader and regression tests](reader.patch)

On the separately seeded June course the logs obscured the middle river lane. The frozen revision filled bay four at 38.6 seconds and bay five at 54.4. The earlier player crossed two river lanes and reached no bay. Both answered 449 of 449 turns. Before the first move, traffic differed from both earlier courses on all four road lanes. Across the six games, the scorer's continuous routes matched each change in the pictured bay occupants. [Watch the 10-second fresh-course comparison](two-on-unseen-traffic.mp4) · [Second June landing](second-frog-on-fresh-traffic.jpg) · [All six scorecards](paired-results.json)

## Checking the next picture

On the earlier May recording, the revised reader found moving support on all 232 eligible turns. Projecting the visible logs forward by one 0.2-second turn put 23,700 of 23,982 predicted log samples on actual wood in the later picture (**98.8%**). It labeled 282 water samples as wood and missed 75 wood samples. The earlier reader produced no usable span on those turns. The referee samples the original full-resolution camera after the prediction. It skips ambiguous boundaries. [Earlier counts](edge-support-baseline.json) · [Revised counts](edge-support-trial.json) · [Forecast check](support.py)

The revised notebook is `9befac134ffb5cf658265b05e233ef5590b886810c30110ee5ca27d234789828`. Start from the combined Minesweeper release source, apply the four-frog patch first and this study's patch second, then run `python build_submission.py trial.ipynb`. Both notebooks rebuilt byte for byte before the fresh comparison. [Release source](https://github.com/lucronn/sdcp/releases/download/combined-minefield-reader/practice-source.tar.gz) · [Four-frog patch](../multiple-frogs/reader.patch) · [Study registration](https://github.com/lucronn/sdcp/issues/143#issuecomment-7965921963) · [Freeze before the June games](https://github.com/lucronn/sdcp/issues/143#issuecomment-7965946167)

The revision also replayed all seven Linux Minesweeper boards from the preceding release. It returned the same input on **2,093 of 2,093 recorded turns**, including the 459-pixel winning board. [Seven recording hashes and results](prior-inputs.json) · [Replay code](prior_boards.py)

## Selected contest notebook

The river-edge notebook is available as a tagged release. On Ubuntu 24.04 it crossed the monochrome board in **9.25 seconds** in both layouts. The previous release stayed on the starting bank. All four runs received **149 of 149 turns**. In the four standard short games, the players matched on all 596 controls and all 596 decision pictures. Both save layouts passed. The previous suite passed 628 tests and the new suite passed 641. Installing the release source rebuilt the exact notebook and passed all 641 tests again. [Download the notebook and original games](https://github.com/lucronn/sdcp/releases/tag/river-edge-crossing) · [Native scorecards](native-results.json) · [Selection receipt](selection.json) · [Published file checksums](release-assets.json)

To check the native archive, extract it and run `python native.py /path/to/extracted --study transfer/river-edges --check transfer/river-edges/native-results.json` from the moving-lanes directory in this repository.

Extract the two archives into separate directories. The earlier archive supplies the original March and May controls. The second supplies both new notebook builds and the four new game recordings. With Python 3.12, NumPy and Pillow, run the command below from this directory. [Earlier originals](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/multiple-frogs-90s.tar.zst) · [Four new games and notebooks](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/river-edges-90s.tar.zst) · [Archive size and checksum](archive.json) · [Native Linux qualification](https://github.com/lucronn/sdcp/actions/runs/51159013799)

```sh
python games.py /path/to/earlier /path/to/latest --check paired-results.json
python support.py /path/to/earlier/new-may-90 /path/to/latest/notebooks/river-edge-1.ipynb
```
