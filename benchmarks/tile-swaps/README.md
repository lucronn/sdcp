# Playing a tile swap from the picture

I gave my player an easy opening. Move the yellow tile one space right and it clears two columns of three. It spent the entire round thinking about it.

I added a way to read rows and columns from the camera and check each neighboring pair. On an 8×8 board that’s 112 pairs. I count the tiles in the lines each move makes, counting intersections once. The player picks the largest immediate clear. For two clicks it waits for the first click to register and the selection outline to appear. After a drag or a second click, it waits for a changed, settled board. [Change](swaps.patch) · [Opening before](parent-opening.json) · [Opening after](trial-opening.json)

## Two 30-second games

| Same opening for both players | Earlier swaps | New swaps | Tiles cleared | Invalid swaps |
| --- | ---: | ---: | ---: | ---: |
| 8×8, two clicks | 0 | 36 | 133 | 0 |
| 7×6, one drag | 0 | 36 | 144 | 0 |

All 72 swaps cleared as many tiles as the visible board allowed in one move. The referee checked the gestures, flashes, counters and refills across 2,384 pictures and 592 acknowledgments. No input timed out. I played the click round with the previous player first and reversed the order for the drag round. The 42-second recording slows down the opening moves and speeds up the rest. [Watch](../../media/practice-demos/tile-swaps/swaps.mp4) · [Results](comparison.json) · [Cameras and inputs](cameras.tar.xz) · [Edit timings](film.json)

I wrote both practice games and used their layouts during development. A browser setup error initially produced a blank screen. Once fixed, I used a separate probe to make four valid moves and one deliberate error on each board. A simulated acknowledgment in the layout generator also arrived a frame early. I corrected it against the SDK before freezing either player for the comparison. [Probe](smoke-audit.json) · [Protocol](protocol.md) · [Registration](https://github.com/lucronn/sdcp/issues/379)

## Would it pick a good move on a new board?

I froze both players and the generator before drawing 120 new boards. I needed 114 legal swaps, each maximizing the immediate clear. I kept all 120 boards, across three screen sizes, four sets of instructions and both gestures. [Draw](draw.json) · [Generator](trials.py) · [Earlier decisions](parent.json) · [New decisions](revised.json)

The previous build skipped all 120. The revision found a maximum clear on **120 of 120**, removing 668 tiles. Picking uniformly among legal moves would average 3.36 tiles per board. This player averaged 5.57. I computed that baseline from all 2,149 legal options, giving each board the same weight. On 98 boards the choice made a difference. The other 22 had equally good legal choices. [Independent scoring](review.py) · [Totals](results.json)

It also waited on all 120 blocked cases, including an incomplete grid, a stale or moving picture, busy input and incompatible instructions. The 95th percentile for the opening decision was 4.69 ms on the Mac. The test rewards the current move. It says nothing about favorable refills or the score on an unseen competition game.

## Build and replay

- The [five focused tests](test_swaps.py) and all [1,112 installed tests](tests.json) passed. The earlier shot check gave 168 hits and zero errors on 336 controls. Both wording sets matched the prior results at 44/48 and 36/48. All 596 public starter pictures and actions matched. [Shots](shots.json) · [Controls](controls.json) · [Objectives](objectives.json) · [Starter games](stock-comparison.json)
- The formatted notebook takes 1,055,772 bytes. Kaggle’s CLI serialized it to 936,067 bytes, leaving 112,509 bytes in the 1 MiB upload limit. [Build](build.json) · [Upload](serialization.json)
- I checked all 36 code cells, eight native helpers and both edited Python files from the private offline CPU save. The downloaded player repeated 298/298 actions on 1,192 pictures with 296 acknowledgments. I selected it for practice. The leaderboard still reflects my earlier entry. [Hosted run](hosted.json) · [Files](returned-files.json) · [Replay](download.json) · [Selection](selection.json) · [Submission rehearsal](rehearsal.json)

## Reproduce the checks

Use the full benchmarks tree. I used Python 3.12.11, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0, the GGA 1.3 practice dependencies including grpcio-tools, pandas, PyArrow and Pydantic, and z3-solver. The player needs a compiler for its eight helpers. The film uses FFmpeg with libx264.

Run these commands in this folder. Set `RUNS` to the practice runs directory and `parent` to the [#378 notebook](../clear-shots/README.md#reproduce-the-checks). The [freeze](freeze.json) pins the kit and practice runner. The layout audit recreates the pictures, checks the recorded actions and keeps their original timings.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
python -I -B review.py . .. "$KIT" | cmp results.json -
out=$(mktemp -d)
tar -xf cameras.tar.xz -C "$out"
python -I -B build.py "$parent" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
python -I -B test_swaps.py "$out/trial" "$KIT"
book="$out/trial/sdcp-contest.ipynb"
python -I -B play.py freeze "$out" "$RUNS" .. "$parent" "$book"
cmp freeze.json "$out/freeze.json"
python -I -B compare.py "$out" .. "$out/kits/click" "$out/comparison.json"
cmp comparison.json "$out/comparison.json"
python -I -B replay.py "$out" .. "$out/local.json" --local
python -I -B film.py "$out" ../../site/fonts "$out/swaps.mp4"
```

The [local replay](local-replay.json) records the action and module hashes. Compiler temporary paths can change native binary hashes. For a new browser run with the practice runner and Chromium installed, use an empty folder.

```sh
fresh=$(mktemp -d)
python -I -B play.py freeze "$fresh" "$RUNS" .. "$parent" "$book"
python -I -B play.py play "$fresh" "$RUNS" .. "$parent" "$book"
python -I -B compare.py "$fresh" .. "$fresh/kits/click" "$fresh/comparison.json"
```
