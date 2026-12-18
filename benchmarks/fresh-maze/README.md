# A fresh maze for the battery budgets

I chose March 11 before playing this layout. Each notebook gets ten minutes. The previous notebook can remember room settings. The selected notebook can also learn how much charge to save after a route ends in a dead battery. If neither run revisits a room where it learned a target, the same comparison goes to March 12. [Original issue](https://github.com/lucronn/sdcp/issues/5) · [Frozen notebook hashes and dates](experiment.json)

## March 11

Both agents made the same 2,999 decisions. Their first attempt reached **3,848 points on floor 52** at 6:26.6. They ran out of charge 0.4 seconds later. Their second attempt reached **748 points on floor 22** before time expired. The learned targets covered floors 28 through 52, so neither retry reached a room where those targets applied. [Both attempts and receipts](2026-03-11/comparison.json) · [Original opening](2026-03-11/pictures/b3f55ddb2a9772eba45200881bef1f8b1ae7e3b895b020254e372babb4554f28.jpg) · [Peak score picture](2026-03-11/pictures/d78ebf0561bf1747c3f303651855ece202715cf280ce440418f966c6ca5548fc.jpg)

![Score on March 11. Both notebooks follow the same path through a 3,848-point first attempt and a 748-point retry.](../../media/maze-2026-03-11.png)

## March 12

The previous notebook peaked at **360 points on floor 15**. The selected notebook matched that score at 2:09.2, first beat it at 6:22.2, and reached **627 on floor 19** at 9:56. Both runs received all 2,999 scheduled observations. [Both runs and original pictures](2026-03-12/comparison.json) · [627-point picture](2026-03-12/pictures/95b8c7e4c2a6cee2b50e271b748f1bbd50984278c960c0ec01e3e621f244db1a.jpg)

![In-game score over ten minutes. The first attempts overlap at 360. The selected notebook later reaches 416 and 627.](../../media/maze-2026-03-12.png)

| Attempt | Previous score | Deepest floor | Selected score | Deepest floor |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 360 | 15 | 360 | 15 |
| 2 | 24 | 4 | 24 | 4 |
| 3 | 45 | 5 | 40 | 5 |
| 4 | 55 | 5 | 416 | 16 |
| 5 | 105 | 7 | 627 | 19 |
| 6 | 78 | 6 | — | — |
| 7 | 240 | 12 | — | — |

The previous notebook was still playing attempt 7 at the time limit. The selected notebook was on attempt 5. Each earlier attempt ended in a pictured depletion followed by a verified restart.

The third attempt produced the first different move at **3:37.2**. On the same floor-3 picture, the previous notebook went down and the selected notebook went right. The game accepted both inputs. The selected notebook had learned to keep **36 charges** for floor 4 from a depletion on the preceding attempt. It reached floor 4 in 7.6 seconds after that decision. The previous notebook took 14.2 seconds. Both arrived with **37 charges**. The previous notebook had collected one more nutrient. [Common decision picture](2026-03-12/pictures/c5a515fc16bc40a42b082d0583b71ca554e711ec271f81fd0ec7c1086a2d5750.jpg) · [Previous arrival](2026-03-12/pictures/901c2551d82ec27b335c2495d697554fb878675d752ffe0474499f077e5a1404.jpg) · [Selected arrival](2026-03-12/pictures/1350817e9b7389e7a1818d80c761bc69eb9df9acadf07dd39f783f64c39dc08e.jpg)

## Reproduce the measurements

From the repository root, run the first command with Python 3.10 or newer. The second also needs Pillow. It reads the pictured counters and independently works backwards through earlier rooms to check when a learned charge target first applied.

```sh
python3 benchmarks/fresh-maze/compare.py benchmarks/fresh-maze/2026-03-11/before benchmarks/fresh-maze/2026-03-11/selected
python3 benchmarks/fresh-maze/check_fresh.py
```

Each date contains the score and deepest floor of every attempt, the first frame where controls differed, both action receipts and the observation count. The compressed ledgers contain every received decision, its picture hash, the board and counters read from that picture, and the game's response to the previous control. Original JPEGs for the reported moments are in `pictures/<sha256>.jpg`.

The score is the highest value seen on the local practice display. An attempt marked `open` was still in progress at ten minutes. The comparison calls a move the first difference only if it can match all earlier picture hashes and controls on the scheduled grid.
