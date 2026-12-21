# What went upstairs

My maze player kept arriving on floor seven with seven charge. The nearest battery was nine steps from the entrance. On an earlier visit, two floors down, it had already found a route that gathered two batteries and two flowers. This trial checks whether it can use that route again. [Watch the side-by-side](what-went-upstairs.mp4) · [Watch the full ten-minute trial](full-trial.mp4)

| Second attempt, September 14 | Installed player | Trial |
| --- | ---: | ---: |
| Charge entering floor five | 44 | 44 |
| Charge entering floor six | 30 | 36 |
| Charge entering floor seven | 7 | 13 |
| Game clock on arrival at seven | 1:57.6 | 2:04.6 |

The players agreed on their first 475 pictures and replies. At 1:35.2, the installed player went right and the trial went down. Following the earlier route took seven more seconds. The trial matched all 40 paid arrows and positions, collected both flowers and batteries, and carried exactly the predicted 36 charge upstairs. It kept that six-unit advantage through the next floor. [Paid moves, frames and original picture hashes](crossing.json) · [Original game pictures](original-pictures.tar.xz) · [Photo readings](pictures.json)

## Ten minutes on September 14

| | Installed | Earlier flower trial | Crossing trial |
| --- | ---: | ---: | ---: |
| Best pictured score | 84 | 98 | **957** |
| Highest confirmed floor | 7 | 7 | **29** |
| Attempts depleted on floor seven | 8 | 8 | **1** |
| Scheduled decisions answered | 2,999 | 2,999 | 2,999 |

The trial's five attempts scored 49, 108, 840, 957 and 4. The last attempt was still under way when the clock expired. The published practice reference for this game is 902. [All attempt pictures and scorecards](results.json) · [Practice scoring reference](../../september-maze.json) · [Conditions set before play](registration.md)

I rebuilt the notebook from the public source and played the first 2:24 again. All 719 pictures and replies matched. Floor eight appeared at 2:11.8 with two charge. The next flower brought the counter to twelve at 2:12.2. [Original floor-eight picture](first-floor-eight.jpg) · [The catch 0.4 seconds later](the-next-flower.jpg) · [First picture of floor nine](first-floor-nine.jpg) · [Repeat receipts](repeat.json)

## Other boards

On the independent September 16 maze both notebooks scored 216. All 599 pictures and replies matched in two minutes. I also ran both notebooks' decision code on five older ten-minute records. The installed player reproduced all **14,995** archived replies. The trial reproduced the entire 6,402-point April game. On June 19 it reproduced the first 2,510 replies, including the 4,872-point high, before choosing a different move. [Archive replay receipts](historical-replay.json)

Three earlier routes changed before the old high score. I played those dates for ten minutes each with the trial. On December 11 its best attempt went two floors farther, with four fewer nutrients. [Earlier-board scorecards](retention.json) · [December 11 follow-up](https://github.com/lucronn/sdcp/issues/85)

| Earlier board | Installed best | Trial best |
| --- | ---: | ---: |
| [June 8 game](retention-2026-06-08.tar.xz) | 1,911 | 1,911 |
| [December 11 game](retention-2026-12-11.tar.xz) | 1,260 | 1,216 |
| [December 21 game](retention-2026-12-21.tar.xz) | 1,421 | 1,566 |

I selected the new notebook on my Mac. It passed the registered comparisons and preserved all 596 pictures, 596 replies and four scorecards on the regular short games. I accepted the 44-point December 11 loss alongside the September and December 21 gains. The selected source built the same notebook and passed 478 tests. [Selection record](selection.json) · [Download the notebook and source](https://github.com/lucronn/sdcp/releases/tag/maze-crossing-routes) · [Release checksums](release.json)

## How it works

The player records a crossing only after seeing the next floor. Each move has to agree with an acknowledged arrow, the player's position, the pictured pickups and the change in charge. It stores a few completed routes per room. When an earlier depletion has shown the need for more charge, it prices those routes against its current charge and the game's pickup cap. It can follow a route that beats the best path through stationary batteries and stairs. It checks the next picture before continuing and drops the route if the flowers, counters or controls disagree. [Player patch](candidate.patch) · [Four focused tests](test_crossing_routes.py)

## Reproduce the measurements

Download the [pinned source archive](https://github.com/lucronn/sdcp/releases/download/paddle-command-clock/practice-source.tar.gz). These commands rebuild the notebook and check the original gateway receipts, visible scores, opening dates, turn grids, sampled movie frames and ordinary game comparisons. They use Python 3.11 or newer, NumPy, Pillow, Polars and FFmpeg.

```sh
python prepare.py /path/to/practice-source.tar.gz /tmp/crossing-source /tmp/crossing.ipynb
python measure.py --source /tmp/crossing-source
python camera.py --source /tmp/crossing-source
python repeat.py --source /tmp/crossing-source
python history.py --source /tmp/crossing-source
python film.py
```

With the public organizer kit unpacked, run `python replay.py /tmp/crossing-source /tmp/crossing.ipynb /path/to/kit` to reproduce the predicted fork. The source replay uses original JPEGs for the first 60 turns and the recorder's optical readings thereafter. The practice comparison separately played the notebook through the normal gateway. [Replay result](source-replay.json) · [Notebook identities](identity.json) · [478 local tests](tests.txt)

To reproduce the five earlier archive comparisons, run `python history.py --replay candidate --source /tmp/crossing-source --notebook /tmp/crossing.ipynb --kit /path/to/kit`. That check uses each turn's recorded optical reading where available and the original JPEG where the recording lacks one. It needs the earlier public archives and zstd. [Historical game records](../../../maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/food-value/)

The archives contain the [September 14 installed game](../../september-maze.tar.xz), [earlier flower trial](../trial.tar.xz), [new crossing trial](trial.tar.xz), [September 16 installed game](other-control.tar.xz), [September 16 crossing trial](other-trial.tar.xz) and [four regular games](regular.tar.xz). Scores are readings from the game screen. The practice gateway returned an empty raw score and wrote zero to its output row.
