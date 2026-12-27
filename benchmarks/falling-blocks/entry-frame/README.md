# One picture back

I cleared every row sooner and finished in a dead heat. The faster player placed **63 pieces against 60**. Each cleared **21 rows**. [Watch all four games in 51.5 seconds](../../../media/practice-demos/falling-block-entry/one-frame-back.mp4) · [Inspect every clear](results.json)

| Three-minute board | Rows, selected → trial | Pieces placed | Time of last clear | Time gained |
| --- | ---: | ---: | ---: | ---: |
| A | 11 → 11 | 29 → 31 | 174.45 → 166.85 s | 7.6 s |
| B | 10 → 10 | 31 → 32 | 178.45 → 171.25 s | 7.2 s |

I compared the first clear with the first clear, the second with the second and so on. The trial got there between **2.4 and 8.0 seconds sooner** on all 21 comparisons. I had required at least two extra rows across the pair. I kept the [selected notebook](../../maze-reserves/harvest-step/selection.json). [Target set before play](https://github.com/lucronn/sdcp/issues/332) · [Frozen code and seeds](https://github.com/lucronn/sdcp/tree/cf94a921ab33df280046764f1383b1dd43e19a53/benchmarks/falling-blocks/entry-frame)

## A bar that slipped past the camera check

An earlier test spent **21.6 seconds** watching a cyan bar fall. The controller expected the next piece to appear in the top row. At 103.80 seconds it was already one row lower. The organizer supplied the previous three pictures in that same turn. One of them, taken just 50 milliseconds earlier, still showed the bar at the top. [Original game](../placement/double-descent/confirmed/mac-candidate.tar.xz)

I read the cell centers in one earlier image when the new picture has eight extra squares. Four have to be sitting on the pile or the floor. The other four have to match the piece at the top and move down together. If the picture, colors, timing or support disagree, the player waits. [Entry reader](entry.patch) · [Checks](test_entry_and_descent.py)

On those archived pictures the entry reader asked for a rotation at the start of all three long waits, which lasted 21.6, 19.8 and 18 seconds. It repeated the selected reader's 1,798 decisions on two other recordings. The selected notebook first differed from the recorded player at frame 64 on both diagnostic boards. These replays measure decisions on supplied images. Only the fresh games below measure the result of acting on them. [Frame numbers and cells](replay.json) · [Replay code](replay.py)

## Two taps while the way is clear

The trial also sent two Down taps in a turn after seeing a confirmed press move the piece. It required at least six clear rows. On both boards the two players first chose different moves at 3.20 seconds. The pictures matched through that choice. The game acknowledged both commands at 3.40 seconds. By 3.60 seconds the selected piece had moved one row and the trial piece had moved two. [Descent change](descent.patch) · [First differing pictures and receipts](results.json)

The trial sent 167 pairs on A and 162 on B. **Neither fresh board needed the entry recovery.** Replaying the installed controllers reproduced all 3,596 replies. All four games lasted three minutes with 899 replies and 898 following receipts apiece. The last reply has aggregate organizer evidence only. [Control counts and recovery use](controls.json) · [Replay the controllers](playback.py)

## Original recordings

I used Steven Lambert’s [unmodified practice board](../source.json) with the organizer’s anonymous description and controls. I reversed the playing order on B. The board supplies no numeric score. A separate referee reconstructs each cleared row from the photographed pile, the four landing squares and the next image. [Scoring code](score.py) · [Paired comparison](compare.py) · [Both Ubuntu runs](https://github.com/lucronn/sdcp/actions/runs/52126418493)

| First games | Selected | Trial |
| --- | --- | --- |
| A · seed 3218405094 | [Camera and replies](a-selected.tar.xz) | [Camera and replies](a-trial.tar.xz) |
| B · seed 35559976 | [Camera and replies](b-selected.tar.xz) | [Camera and replies](b-trial.tar.xz) |

## Reproduce

Run the following from this folder with Python 3.12 and the [organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). FFmpeg encodes the video. [Installed package](package.json) · [Pinned board and controls](protocol.json) · [Ubuntu workflow](../../../.github/workflows/practice-entry-frame.yml)

```sh
python -B compare.py --check
python -B film.py one-frame-back.mp4
```

To check the two readers, stage the selected notebook with the [pinned source](../../maze-reserves/harvest-step/selection.json), then build the trial from it. All seven native helpers built and 1,047 installed tests passed locally and on each of the two Ubuntu hosts.

```sh
python -B -c 'from pathlib import Path
from runpy import run_path
from ubuntu import HOST, SELECTED, read
root = Path("parent").resolve()
run_path(str(HOST / "prepare.py"))["stage"](root, notebook_release=read(SELECTED / "selection.json"), keep_source_archive=True)
run_path("../../four-in-a-row/build.py")["install_helpers"](root)'
python -B build.py parent/practice-source.tar.gz parent/kit trial
python -B replay.py parent/source --check
python -B playback.py parent/source trial/installed --check
```
