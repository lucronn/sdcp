# Four missing cells

The old player spent **28.6 seconds** watching a bar fall. The new one moved it left and cleared a row in **4.45 seconds**. On the board that exposed the problem, the count went from **6 rows to 13**. Six new boards produced identical play.

[Watch the 33-second replay](https://lucronn.github.io/sdcp/#replay-ed1c123b8a13dfa0) · [Film measurements](film.json) · [First games](https://github.com/lucronn/sdcp/actions/runs/52178519960) · [Issue 345](https://github.com/lucronn/sdcp/issues/345)

## One frame at a time

The player gets four pictures every 200 milliseconds. At 76.75 seconds the orange piece lands. At 76.80 the bar appears on top and four orange squares vanish. Both players press Left. At 76.85 the orange squares return. The old player sees eight moving squares and waits for a four-square piece it recognizes.

The new player remembers the location and color of the landing for one turn. It checks that the next four pictures show the same bar one row lower, the exact restored pile and a matching receipt for the first Left. If the destination changes, it waits for the press already in flight. Here the gap still needs two steps left. [Player change](bar.patch) · [Tests](test_bar_redraw.py)

At 77.00 seconds the new player sends the second Left. The pictures match through frame 1544. At 1545, only the new player’s bar moves into position. The row fills at 1625 and disappears at 1629. The previous player waits 143 turns and resumes at 2112. [Camera check](measure_bar.py) · [Earlier games](history.json)

## Seven pairs of three-minute games

Each pair uses the same seed. The previous player is the [delayed-drop practice release](https://github.com/lucronn/sdcp/releases/tag/delayed-drop). The table links to the original pictures and command logs.

| Board | Rows before | Rows after | Pieces before | Pieces after |
| --- | ---: | ---: | ---: | ---: |
| U · original | [6](u-selected.tar.xz) | [13](u-trial.tar.xz) | 31 | 35 |
| X | [13](x-selected.tar.xz) | [13](x-trial.tar.xz) | 36 | 36 |
| Y | [11](y-selected.tar.xz) | [11](y-trial.tar.xz) | 36 | 36 |
| Z | [11](z-selected.tar.xz) | [11](z-trial.tar.xz) | 37 | 37 |
| AA | [11](aa-selected.tar.xz) | [11](aa-trial.tar.xz) | 37 | 37 |
| AB | [12](ab-selected.tar.xz) | [12](ab-trial.tar.xz) | 36 | 36 |
| AC | [10](ac-selected.tar.xz) | [10](ac-trial.tar.xz) | 36 | 36 |
| **Six new boards** | **68** | **68** | **218** | **218** |

The rule fired just once, on U. All 5,394 decisions and 21,576 supplied pictures matched across the six fresh pairs. That limits the measured gain to the original failure. The game supplies a null practice score and the gateway records 0.0. The table uses visible rows and pieces. [Registration](https://github.com/lucronn/sdcp/blob/5367cefdebc99c6acde0c1e88a08f1012f42b079/benchmarks/falling-blocks/bar-redraw/protocol.md) · [Run manifest](run.json) · [Results](results.json)

## Counting the last piece

I left two references to the previous double-tap test in the first report script. It stopped with `KeyError: 'both_taps_seen'`. I fixed the summary to use the published bar, row and placement checks and replayed the same 14 recordings.

On U the standard counter anchored to the picture with the missing cells. The separate bar check specified before play follows the bar all the way to the complete row and compares the shifted remainder against frame 1629. The report retains the original mismatch alongside the recovered clear.

On AB the [first count](initial-count.json) failed the placement check because the clock ended before another piece entered. I added a final-picture check after seeing that result. In both games frame 3592 shows a completed row. Frames 3593 through 3596 show exactly the 24 remaining cells, with the expected positions and colors. Twelve verified clears removed 120 more cells. That accounts for 144 squares, or **36 pieces**. The checker reproduces both reports. [Counting code](results.py)

## Reproduction and development

The two public notebooks differ in one cell. All 1,112 candidate tests passed. The rebuilt players reproduced 12,586 replies. I checked 12,572 receipts and 50,344 pictures across the 14 games. All 24,700 other-game decisions and 897 alternate-layout moves matched the previous build. The development notebook passed 1,106 tests and reproduced all 6,293 candidate replies. I qualified the three changes together on [eight more boards](qualification.md) and selected this release for the contest.

[Practice download](https://github.com/lucronn/sdcp/releases/tag/bar-redraw) · [Notebook identity](package.json) · [Development build](development.json) · [Installed replay](installed-replay.json) · [Other games](regression.json) · [Previous replies](controls/live-selected.json) · [Trial replies](controls/live-trial.json)

## Replay the checks

Use a full checkout, Python 3.12, a C++17 compiler, JPEG headers, FFmpeg for the film and the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Run these checks from this directory. They verify the cameras, reports and comparison independently of a live game.

```sh
python history.py | cmp - history.json
python results.py --check
python regression.py controls --check
python film.py /tmp/four-missing-cells.mp4
```

To rebuild both players, choose an empty folder and run the commands below. The [Ubuntu workflow](../../../.github/workflows/practice-bar-redraw.yml) also installs Chromium for fresh games. A new live pair uses `python pair_games.py /tmp/another-pair u`.

```sh
python -B - <<'PY'
from pathlib import Path
from runpy import run_path
from pair_games import prepare, read

root = Path("/tmp/bar-replay")
evidence = root / "evidence"
evidence.mkdir(parents=True)
prepare(root, evidence, read(Path("protocol.json")))
run_path("../../four-in-a-row/build.py")["install_helpers"](root / "selected")
PY
root=/tmp/bar-replay
python -B replay_games.py "$root/selected/source" "$root/selected/kit" selected | cmp - controls/live-selected.json
python -B replay_games.py "$root/trial/installed" "$root/selected/kit" trial | cmp - controls/live-trial.json
```

Add `--archived` to either replay command to check the previous games against its corresponding `old-` file. The separate [control procedure](../cleared-entry/qualification.md#replay-the-checks) uses the same racing, mixed, instructions and maze cameras. The second layout uses [three alternate courts](../early-reveal/nested.py).
