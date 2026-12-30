# What one missed tap costs

I played twelve development games with a timer that taps Space every 400 ms. I replayed each game twice, once without its tap at 12.2 seconds and once without its tap at 30.2 seconds. Each replay changed exactly one command. The pictures matched up to the frame when that command took effect.

Ten seconds later, tapping had the higher best score **2** times, skipping won **5** times and **17** pairs tied. In DESCENTS, pressing at 12.2 seconds yielded a best of 90 by the cutoff. Skipping that tap yielded 94. In TEETER, pressing at 12.2 seconds yielded a best of 9 by the cutoff. Skipping that tap yielded 8.

![Original game pictures at the shared decision and ten seconds after the tap was delivered.](comparison.png)

[Full results and pictured score witnesses](results.json) · [Verified camera archives](games/) · [Figure and source frames](figure.json) · [Registered plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8212855280)

## The training signal

The earlier [Colab model](../press-forecast/README.md) learned where the picture would change. To train a player to choose a move, I want examples where the choice changes the points. I fixed three thresholds before playing. At least six of 24 decisions had to produce different best scores within ten seconds, on at least four games, with at least one win for each action. I measured **7 decisions across 6 games**. The panel met all three thresholds.

A player that always keeps the scheduled tap picks a winning or tied action in **19 of 24** cases. The other five are the examples where choosing to skip pays off.

| Measure | Tap higher | Skip higher | Tied | Unavailable |
| --- | ---: | ---: | ---: | ---: |
| Best score through 5 s | 0 | 5 | 19 | 0 |
| Best score through 10 s | 2 | 5 | 17 | 0 |
| Highest current score observed during the first 5 s | 0 | 5 | 16 | 3 |
| Highest current score observed during the first 10 s | 3 | 5 | 14 | 2 |

The primary measure is the highest score or high score confirmed by two consecutive pictures on the same counter. Both runs start with the same confirmed best. An old high can survive a death and produce a tie even when the two games look different. The current-score check counts only pairs of readings wholly inside the window. A missing reading stays missing. The windows start at actual input delivery, four frames after the request. [Grading code](grade.py)

## All twelve games

Each cell shows the best points for **tap / skip** by ten seconds after delivery. Points use each game’s own scale. I tried one seed per game.

| Game | 12.2 s tap | 30.2 s tap |
| --- | ---: | ---: |
| JUMPON | 0 / 0 | 1 / 1 |
| ZARTAN | 72 / 72 | 72 / 72 |
| FORFOUR | 0 / 0 | 0 / 0 |
| DESCENTS | 90 / 94 | 90 / 90 |
| TEETER | 9 / 8 | 17 / 19 |
| FROOOOG | 3 / 3 | 5 / 5 |
| TILTED | 80 / 81 | 88 / 88 |
| ANTLION | 0 / 0 | 2 / 9 |
| TTFENCE | 1914 / 1612 | 2584 / 2584 |
| MONJUM | 6 / 6 | 28 / 28 |
| ROLFRG | 121 / 121 | 146 / 175 |
| FLOATER | 145 / 145 | 145 / 145 |

The original twelve timer recordings and 24 altered minutes supplied **10,764 replies, 10,728 following receipts and 43,056 pictures** across 36 distinct runs. The final decision in each minute has no later receipt. There were **0** rejected altered attempts. These are familiar public practice games by ABA Games. The twelve games held back from the previous vision training were kept out of this panel. Kaggle evaluates every submission on 32 games, including 28 undistributed games, and computes the public score on 16. These native points do not estimate that score. [Original six timers](../one-key/README.md) · [Next six timers](../score-feedback/README.md) · [Game license](../one-key/LICENSE.txt) · [Competition dataset](https://www.kaggle.com/competitions/generalist-gaming-agent/data)

## Reproduce the comparison

Use Python 3.12 and the [practice setup](../one-key/README.md#rebuild-and-replay). In this folder, `KIT` points to the organizer SDK, `SOURCE` to the practice runner, `CACHE` to the pinned game packages and `OUT` to a new directory. These commands check the complete delivered camera and input records. The figure uses Pillow and the documented font fallback in [figure.py](figure.py).

```sh
set -e
mkdir -p "${OUT:?}"
python -I -B study.py ../.. "$KIT" "$OUT/freeze.json"
cmp freeze.json "$OUT/freeze.json"
python -I -B grade.py ../.. "$KIT" "$SOURCE" "$CACHE" freeze.json . --check
python -I -B figure.py ../.. . "$OUT/comparison.png" > "$OUT/figure.json"
```

To play the altered minutes again, use the same browser, game sources and seed. The capture checks all 299 physical commands, every receipt and every picture through delivery against the original. A late reply is legal in competition. For this comparison it would also change the timing of the input tape, so the checker records it as an invalid attempt. If a capture is rejected, its evidence stays on disk. Rerunning the same command with `--retry-invalid` plays the original schedule again.

```sh
for game in jumpon zartan forfour descents teeter froooog tilted antlion ttfence monjum rolfrg floater
do
    for frame in 244 604
    do
        python -I -B capture.py ../.. "$KIT" "$SOURCE" "$CACHE" freeze.json "$OUT/replay" "$game" "$frame" --retry-invalid
    done
done
python -I -B grade.py ../.. "$KIT" "$SOURCE" "$CACHE" freeze.json "$OUT/replay" --record
```
