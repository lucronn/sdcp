# Did the arrow move anything?

I caught the player pressing Right after the tiles had already gone as far right as they could. The judge gave it credit for one of those presses.

I fixed the timing of the check, replayed the previous notebook, then ran the revised player for the same 30 seconds. Both saw the same starting positions and instructions. All inputs went through the offline organizer.

| First seed | Previous player | Revised player |
| --- | ---: | ---: |
| Keys sent | 56 | 54 |
| Confirmed slides | 52 | 53 |
| Presses that could move nothing | 2 | 0 |
| Recording ended too early to judge | 2 | 1 |
| Verified merge points | 452 | 460 |

The gain on this board was **one confirmed slide and eight points**. The remaining press reached the game at frame 596, the last picture I had. I counted zero points for it. [All 56 earlier presses](before.json) · [All 54 revised presses](after.json)

## The second board went the other way

On a fresh seed the older player made **56 confirmed slides for 420 points**. The revised one made **50 for 396**. The older run had five unresolved presses, including four inside the recording. The revised run had one at the end. Both returned every one of the 149 decisions. [Fresh pair](fresh.json)

The first attempt at this comparison lost five decision windows while I was running other local tests. I kept that failed run and repeated both sides on the same seed. In the incomplete run the challenger recorded 45 verified slides and 380 points. Four presses overlapped missing views and the last ran out of pictures. [Incomplete pair](interrupted.json)

Across the two complete comparisons the earlier player earned **872 confirmed points** and the revised player **856**. I kept the drag notebook as the candidate for the next ranked decision. The new results show why a single good run is a poor selection rule.

## How I checked the animation

The game draws 20 frames a second. The player makes five decisions a second. The [earlier judge](../unfamiliar-game-coverage/movement.json) sampled the board at decisions, even if a tile was halfway across the screen. It confirmed 46 slides and 416 points. Applied to the faster player, that same check confirmed just 29 slides. It often lost sight of both ends of a move.

The [revised judge](judge.py) finds the actual input receipt, checks the still-visible opening position and looks for a complete slide followed by exactly one new 2 or 4. It reads the tile labels twice and computes the points from the merged tiles. The player has no access to this check.

Of the original 46 credits, 44 survived. One was a wasted press. One ran past the end of the recording. Eight previously unexplained transitions were legal. Three moves in the new count of 52 had a short interval before the following key. For these, I required visible motion across the grid before that next key and matching readings of the completed move in two subsequent pictures. Excluding all three leaves 49. All 53 revised successes had enough time for direct confirmation.

I replayed the intervening [drag notebook](../directed-drags/README.md) to isolate the effect of the new code. It repeated all 149 decisions and decision images from the original movement run. Of the 596 camera images, 67 intermediate frames differed. All 56 reconciled outcomes matched. [Builds and checks](results.json)

## What the player changed

A moving tile can look centered in the wrong square. The player now checks whether the board matches the previous slide plus one new tile before planning again. After 600 ms it can recover a lost transition. The two earlier redundant presses became waits in a [replay of both short sequences](check_windows.py).

To save a 200 ms turn during animation, the player first checks the key receipt and visible movement across a gap. If the usual unanimous check fails, it asks the existing planner about every possible new tile. An early direction needs a strict majority and has to move the board in every case. It then waits for evidence of both changes. A legal choice can still earn fewer points than waiting for the actual tile. [Builder](build_slide.py) · [Decision rule](majority.py.inc)

## Contest checks

The integrated build preserved 96 movement-table cases, 216 prior moves, 22 waits, 144 moving hits, 120 drag assignments and 112 fresh drag layouts. All 1,112 installed tests passed. The four public game openings matched the scored notebook on 596 decisions and images with zero timeouts. [Game-by-game results](stock.json)

Kaggle ran the private CPU save with internet disabled. I matched the 34 cells, 32 Python modules and seven compiled helpers. The notebook SHA-256 is `da07c86f705c7b77a9cae022a5469fbf9027d23531aa55c11bf3d4da513c7c66`. The leaderboard still reflects the earlier 0.164 entry. These 30-second trials measure a practice game. [Save receipt](hosted.json) · [Scored entry](../falling-blocks/bar-redraw/leaderboard.json) · [Issue 358](https://github.com/lucronn/sdcp/issues/358)

## Reproduction

Use the [practice setup](../unfamiliar-game-coverage/README.md#reproduce-the-trials) and [drag builder](../directed-drags/README.md#reproduction) in the same checkout. Start with the reconstructed drag notebook in `$OUT/trial`. I used Python 3.14.6 with Pillow 12.3.0 for the isolated replays and Python 3.12.11 with the practice dependencies and Chromium 148.0.7778.96 for play. The recognition code comes from the pinned bar-redraw source. The two standard runs hold the kit, control table, date and seed constant.

```sh
python3 -B build_slide.py "$OUT/trial/sdcp-contest.ipynb" "$SOURCE" "$OUT/revised"
python -B ../unfamiliar-game-coverage/play_moves.py "$RUNS" .. "$OUT/before" --fetch-assets --candidate "$OUT/trial/sdcp-contest.ipynb"
python -B ../unfamiliar-game-coverage/play_moves.py "$RUNS" .. "$OUT/after" --fetch-assets --candidate "$OUT/revised/sdcp-contest.ipynb"
python3 -B judge.py "$OUT/before/numbers" "$SOURCE" .. "$OUT/before.json"
python3 -B judge.py "$OUT/after/numbers" "$SOURCE" .. "$OUT/after.json"
python3 -B check_windows.py "$OUT/after/numbers/game/notebook" "$KIT" "$OUT/before/numbers/game"
python3 -B replay_drags.py "$OUT/revised" "$KIT" "$OUT/transfer.json" --sha256 da07c86f705c7b77a9cae022a5469fbf9027d23531aa55c11bf3d4da513c7c66
```

For the second seed, reuse the game files from the first offline package. In a fresh runs directory make the following link once. A second call without `--play` rechecks the saved cameras and compares the JSON byte for byte.

```sh
mkdir -p "$RUNS/number-merge-gateway-20261220"
ln -s "$(realpath "$OUT/before/numbers/kit/assets/field")" "$RUNS/number-merge-gateway-20261220/source"
python -B paired_seed.py "$RUNS" .. "$OUT/fresh" --play "$OUT/trial/sdcp-contest.ipynb" "$OUT/revised/sdcp-contest.ipynb"
python -B paired_seed.py "$RUNS" .. "$OUT/fresh"
```
