# Reading the next Tetris piece

I gave the contest player the next piece to plan around. Its forecasts matched 17 subsequent spawns across two fresh boards. The released player still cleared four rows to the trial’s three. I kept the released notebook. Each game answered all 299 scheduled turns. [Watch both boards](two-boards.mp4) · [Watch the first different move](two-boards.mp4#t=21.5) · [Criteria registered before play](https://github.com/lucronn/sdcp/issues/97)

| Board | Player | Confirmed pieces landed | Rows cleared | Points on the final screen | Scheduled replies |
| --- | --- | ---: | ---: | ---: | ---: |
| First | [Release](first-parent/game.tar.xz) | 12 | 3 | 420 | 299/299 |
| First | [Preview](first-trial/game.tar.xz) | 11 | 2 | 320 | 299/299 |
| Second | [Preview](second-trial/game.tar.xz) | 12 | 1 | 220 | 299/299 |
| Second | [Release](second-parent/game.tar.xz) | 12 | 1 | 220 | 299/299 |

![Final game counters for both notebooks on each board](final-counters.png)

On the first board both players saw the same four pictures and made the same move on each of their first 214 turns. At 43.0 game seconds the release rotated the blue piece. The trial moved right. Both pieces landed at 46.25 seconds. The release cleared a row there, and the trial left it on the board. The trial’s own calculation gave both plans one row over two pieces. It preferred the pile it expected after clearing the row with the next piece. That row never cleared during the game. On the second board all 299 actions and all 299 sets of four pictures matched. [Per-turn comparison, pictured locks and next-piece checks](results.json)

## How the preview works

The player measures square spacing on the moving court. It searches beside the court for one connected shape made of four uniformly colored squares. Before it uses the preview to steer, an earlier preview from that area must match a piece that subsequently enters the court. When the check succeeds, it evaluates possible landings for the current piece and the pictured next piece, including any rows the first would clear. With absent or conflicting evidence it uses the released single-piece planner. [Frozen contestant change](falling_blocks.py.patch) · [Unit tests](test_preview.py)

I replayed all 598 trial responses from the frozen notebook. The planner used the preview on 208 turns on board one and 188 on board two. The independent court reader matched nine subsequent pieces on the first board and eight on the second, with zero contradicted forecasts. The clock ended before another piece could confirm the last 14 and 24 readings. At 51.85 seconds on the first trial the next piece appeared, but the adjacent pictures did not confirm the preceding placement under the registered scoring rule. The game’s own final counters are shown above. The organizer supplied no raw scores and wrote zero to its local score files. [Checked game records](results.json)

## Reproduce the comparison

Use Python 3.12 or newer with Pillow, NumPy and Polars. In this directory, download the [released notebook](https://github.com/lucronn/sdcp/releases/download/bounded-racing-car-search/sdcp-contest.ipynb) as `release.ipynb` and run the following commands.

```sh
python ../rebuild.py release.ipynb trial.ipynb --study .
python verify.py trial.ipynb --check
```

The verifier checks all four compressed archives, the original observations and input receipts, the Parquet rows, all 598 trial decisions, and the older 899-turn plain-board replay. It compares the planner’s forecasts with the next four squares entering the court. The additional three unit tests include literal drop simulations on 65 generated piles. The 498 tests in the frozen release source also passed locally with its native helpers compiled. [Notebook identities](identity.json) · [Source suite output](source-tests.txt)

To play the four games again, use the original competition ZIP with the existing [fixture setup](../prepare_kits.py), which verifies the [upstream game files](../../source.json). Pass its A and C registries to the [pair runner](run_pairs.py). Each board keeps the same viewport, date and seed for both players. The scorekeeper reads the original contest pictures outside the participant. [Registered order, clock and release criteria](registration.md)

```sh
python run_pairs.py /path/to/practice-source /path/to/kits/A /path/to/kits/C release.ipynb trial.ipynb /path/to/new-run
python film.py two-boards.mp4
```
