# A fresh maze for the battery budgets

I chose March 11 before playing this layout. Each notebook gets ten minutes. The previous notebook can remember room settings. The selected notebook can also learn how much charge to save after a route ends in a dead battery. If neither run revisits a room where it learned a target, the same comparison goes to March 12. [Original issue](https://github.com/lucronn/sdcp/issues/5) · [Frozen notebook hashes and dates](experiment.json)

## March 11

Both agents made the same 2,999 decisions. Their first attempt reached **3,848 points on floor 52** at 6:26.6. They ran out of charge 0.4 seconds later. Their second attempt reached **748 points on floor 22** before time expired. The learned targets covered floors 28 through 52, so neither retry reached a room where those targets applied. [Both attempts and receipts](2026-03-11/comparison.json) · [Original opening](2026-03-11/pictures/b3f55ddb2a9772eba45200881bef1f8b1ae7e3b895b020254e372babb4554f28.jpg) · [Peak score picture](2026-03-11/pictures/d78ebf0561bf1747c3f303651855ece202715cf280ce440418f966c6ca5548fc.jpg)

![Score on March 11. Both notebooks follow the same path through a 3,848-point first attempt and a 748-point retry.](../../media/maze-2026-03-11.png)

## Reproduce the measurements

From the repository root, run the first command with Python 3.10 or newer. The second also needs Pillow. It reads the pictured counters and independently works backwards through earlier rooms to check when a learned charge target first applied.

```sh
python3 benchmarks/fresh-maze/compare.py benchmarks/fresh-maze/2026-03-11/before benchmarks/fresh-maze/2026-03-11/selected
python3 benchmarks/fresh-maze/check_fresh.py 2026-03-11
```

Each date contains the score and deepest floor of every attempt, the first frame where controls differed, both action receipts and the observation count. The compressed ledgers contain every received decision, its picture hash, the board and counters read from that picture, and the game's response to the previous control. Original JPEGs for the reported moments are in `pictures/<sha256>.jpg`.

The score is the highest value seen on the local practice display. An attempt marked `open` was still in progress at ten minutes. The comparison calls a move the first difference only if it can match all earlier picture hashes and controls on the scheduled grid.
