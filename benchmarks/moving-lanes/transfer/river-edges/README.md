# Reading water at both edges of a lane

On the May Frogger course, logs covered most of the center of the final river lane. The earlier reader picked wood brown as the background color. It spent 232 turns just below that lane without finding a landing place. The revision checks both edges of the lane in two pictures. It requires some of the same color to be visible between the logs. [See the opening and the three landings](reading-the-water.mp4) · [Original third landing](third-frog-home.jpg)

| 90-second practice course | Earlier player | Revised player |
| --- | ---: | ---: |
| May | 0 of 5 bays | 3 of 5 at 12.0, 32.8 and 42.4 s |
| March reference | 4 of 5 bays | Same 4 of 5 |

Both May players received all 449 turns. The first changed decision was an upward hop at 10.0 seconds. Each arrival has an unbroken route through all eleven rows and a new frog on the bank. On the March reference the revision reproduced all 449 decisions and all 1,796 delivered pictures. The two additional tests bring the source suite to 641 passes. [May scorecard](edge-1-may-score.json) · [First different move on the archived pictures](edge-1-replay-may.json) · [Reader and regression tests](reader.patch)

## Checking the next picture

On the earlier May recording, the revised reader found moving support on all 232 eligible turns. Projecting the visible logs forward by one 0.2-second turn put 23,700 of 23,982 predicted log samples on actual wood in the later picture (**98.8%**). It labeled 282 water samples as wood and missed 75 wood samples. The earlier reader produced no usable span on those turns. The referee samples the original full-resolution camera after the prediction. It skips ambiguous boundaries. [Earlier counts](edge-support-baseline.json) · [Revised counts](edge-support-trial.json) · [Forecast check](support.py)

The revised notebook is `9befac134ffb5cf658265b05e233ef5590b886810c30110ee5ca27d234789828`. Start from the combined Minesweeper release source, apply the four-frog patch first and this study's patch second, then run `python build_submission.py trial.ipynb`. Both notebooks rebuilt byte for byte before the fresh comparison. [Release source](https://github.com/lucronn/sdcp/releases/download/combined-minefield-reader/practice-source.tar.gz) · [Four-frog patch](../multiple-frogs/reader.patch) · [Study registration](https://github.com/lucronn/sdcp/issues/143#issuecomment-7965921963) · [Freeze before the June games](https://github.com/lucronn/sdcp/issues/143#issuecomment-7965946167)
