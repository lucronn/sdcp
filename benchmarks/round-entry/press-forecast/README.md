# What changes if I tap Space?

I gave SDCP the last four pictures and asked which parts of the screen would change over the next 200 milliseconds of play. The small vision model cut prediction error by **33.7%** compared with repeating the last motion.

Then I told it what I was about to do. That made it **0.9% worse**.

[Train in Colab](https://colab.research.google.com/github/lucronn/sdcp/blob/main/benchmarks/round-entry/press-forecast/train.ipynb) · [Training notebook](train.ipynb) · [All twelve results](results.json) · [Training run](fit.json) · [Weights and reference maps](motion.safetensors)

## Two choices from the same position

I found 23 places where two recorded runs had the same pictures, key states and past moves and chose different actions. I asked the model to predict the screen change for each choice. I checked which way of matching the predictions to the two actual outcomes gave the lower total error.

![At the same point in two games, predicted and observed regions of change after pressing Space or waiting. The top pair matches correctly. The lower pair is reversed.](comparison.png)

In GPRESS the model expected a bigger change at the bottom after the tap. In TWHOLS it made almost the same prediction twice and got the pairing wrong. The forecasts are fuzzy. Matching the two outcomes is easier than predicting exactly where every square will move. [All 23 sets of maps](pairs.npz) · [Figure code](figure.py)

| Time of choice | Paired positions | Distinct outcomes | Correct matches |
|---|---:|---:|---:|
| 0.20 s | 11 | 11 | 11 |
| 0.60 s | 8 | 7 | 6 |
| After one second | 4 | 0 | 0 |
| Total | 23 | 18 | 17 |

All 18 distinguishable pairs came from the opening. In five other pairs both moves produced the same change map at this scale. A simple check I added afterward, assigning the bigger total change to the longer press, got 15 of 18. The test still needs examples where two moves during play produce different consequences.

## What the models saw

Each decision comes with four pictures 50 ms apart. I reduced each 640 × 400 JPEG to a 32 × 20 grayscale image. The two versions see the latest image, changes among those four images and the current Space key state. One also gets the proposed input, grouped as wait, 100 ms tap or longer hold. Each outputs one number for each of the 640 squares.

The picture at a delivery frame comes just before the game receives the new input. For a decision at 0.60 s I measured the change between 0.80 and 1.00 s. The model only sees pictures through 0.60 s. Each target is the absolute difference in grayscale intensity divided by 32 and capped at one. The illustration uses a square-root brightness scale to show faint predictions. The test uses the original values. [Picture and delivery checks](observations.py) · [Offline predictor](forecast.py)

## Twelve games kept out of training

The recordings contain 17,940 decisions. The last two in each minute lack a full outcome, removing 120. Another 7,890 repeated the same history and command. That leaves **9,930 forecasts**. The 6,145 moving cases have a visible change in at least one square.

I averaged squared errors over squares, then examples within a game, then equally across the twelve games. Lower is better. The simple controls predict zero everywhere or repeat the change from the first to the fourth incoming picture.

| Forecast | All cases | Moving cases |
|---|---:|---:|
| Predict no change | 0.022415 | 0.035860 |
| Repeat the latest motion | 0.022324 | 0.035019 |
| Pictures and current key state | 0.014811 | 0.023423 |
| Same information plus the proposed command | 0.014943 | 0.023652 |

The model that knew the next move beat the better simple control by **33.1%**. It beat the other trained version on **one game out of twelve**. I wanted at least 10% over the simple controls, 1% over the other model and wins on eight games. Each model also had to agree with its own exported checks within 0.0001. The action model needed a majority of correct matches over at least eight distinct pairs and a 95th percentile under 25 ms. It missed the two comparisons with the other trained model. I kept it out of the player. [Frozen criteria and inputs](freeze.json) · [Scoring](evaluate.py)

| Game | Cases | Moving | Pictures and key state | Plus next move |
|---|---:|---:|---:|---:|
| [DIVARR](../restart-phrases/transfer/games/divarr/result.json) | 889 | 579 | 0.012981 | 0.013059 |
| [BOARDING](../restart-phrases/transfer/games/boarding/result.json) | 594 | 297 | 0.014062 | 0.014287 |
| [TWHOLS](../restart-phrases/transfer/games/twhols/result.json) | 889 | 550 | 0.008677 | 0.008976 |
| [PARKING](../restart-phrases/transfer/games/parking/result.json) | 693 | 374 | 0.014167 | 0.014339 |
| [SURVIVOR](../restart-phrases/transfer/games/survivor/result.json) | 884 | 697 | 0.019791 | 0.019897 |
| [ROLLS](../restart-phrases/transfer/games/rolls/result.json) | 889 | 556 | 0.008572 | 0.008688 |
| [COLORROLL](../restart-phrases/transfer/games/colorroll/result.json) | 889 | 592 | 0.045938 | 0.046271 |
| [SCAFFOLD](../restart-phrases/transfer/games/scaffold/result.json) | 889 | 511 | 0.002658 | 0.002753 |
| [GPRESS](../restart-phrases/transfer/games/gpress/result.json) | 889 | 567 | 0.018847 | 0.018699 |
| [PINCLIMB](../restart-phrases/transfer/games/pinclimb/result.json) | 755 | 450 | 0.002544 | 0.002549 |
| [RWHEEL](../restart-phrases/transfer/games/rwheel/result.json) | 889 | 517 | 0.019177 | 0.019264 |
| [NOTTURN](../restart-phrases/transfer/games/notturn/result.json) | 781 | 455 | 0.010313 | 0.010537 |

I used these games to evaluate the earlier player and held them out of training for this experiment. The runs share one game library and one seed per game. This test measures where a screen changed, including motion that would have happened anyway. A policy still needs a way to tell whether that change helped it score. [Earlier player test](../restart-phrases/README.md)

## Training and latency

The [first six games](../one-key/summary.json), [next six](../score-feedback/summary.json) and [four later games](../paired-controls/transfer/summary.json) provided 26,312 decisions. I excluded 176 incomplete windows and 8,981 duplicates. The model trained on the remaining 17,155 examples. The training pack holds pictures, the held key, proposed duration and outcome maps. [Training data](train.npz) · [Source hashes and counts](examples.json) · [Game license](../one-key/LICENSE.txt) · [Runtime license](../one-key/runtime-LICENSE.txt)

I trained a 4,657-parameter convolutional model from scratch on a Colab Tesla T4. After six passes, two copies each trained for four more passes on identical batches. The action channels stayed blank in one copy. The training loop took **13.28 seconds** in total. [Training code](train.py)

The Mac’s Apple M4 CPU reproduced all 64 reference maps within 0.000001 per square. The first individual action forecast took 1.89 ms. Across 240 warm forecasts the median was 1.81 ms, the 95th percentile was **2.16 ms** and the maximum was 2.76 ms. This includes decoding four JPEGs already in memory. I sampled every fifteenth eligible decision from the periodic player on each game. A second run from the published files had a 2.67 ms 95th percentile.

## Check the saved result

Run from this folder in the progress repository with Python, NumPy, Pillow and safetensors. Use the original runtime versions from the example report to reproduce the compressed pack byte for byte. The check uses the archive reader and receipt checks in the repository, with offline NumPy inference.

```sh
set -e
OUT=$(mktemp -d)
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -B observations.py .. "$OUT/pack"
cmp train.npz "$OUT/pack/train.npz"
python3 -B evaluate.py check .. "$OUT/pack/train.npz" .
python3 -B figure.py . ../../../site/fonts "$OUT/comparison.png"
```

The NPZ keys combine the game with the decision frame at 20 Hz. In each stack the six planes hold the last picture divided by 255, the forecast without a proposal, two forecasts in the command order from the result file and the corresponding two observed changes. The extra check for longer presses can be reproduced with the following snippet.

```py
import json
import numpy as np
from pathlib import Path

report = json.loads(Path("results.json").read_bytes())
with np.load("pairs.npz", allow_pickle=False) as maps:
    answers = []
    for game in report["games"].values():
        for pair in game["pairs"]:
            if pair["outcome"] == "identical":
                continue
            first, second = maps[pair["key"]][4:]
            left, right = pair["ms"]
            answers.append((left - right) * (first - second).mean() > 0)
    print(sum(answers), len(answers))
```

## Train again

[The Colab notebook](https://colab.research.google.com/github/lucronn/sdcp/blob/main/benchmarks/round-entry/press-forecast/train.ipynb) downloads the verified training pack, runs the trainer, checks the export on CPU and saves a ZIP. Unpack it into a new directory named `"$OUT/new"` or run the local training command below with PyTorch installed. Use the same shell as above. A new fit can produce slightly different predictions.

```sh
python3 -B train.py train.npz "$OUT/new"
```

Run both of these commands on the new fit.

```sh
python3 -B evaluate.py freeze .. train.npz "$OUT/new"
python3 -B evaluate.py record .. train.npz "$OUT/new"
```
