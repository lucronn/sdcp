# Solving a sliding puzzle with one more row

I gave the current notebook and a trial the same scrambled board and the same arrow-key instructions. The current player waited for all 40 seconds on both rectangles. The trial solved both. The opening picture was identical for each pair. [Watch the 20-second comparison](../../../media/practice-demos/rectangular-fifteen/one-more-row.mp4) · [Download the trial and recordings](https://github.com/lucronn/sdcp/releases/tag/rectangular-fifteen-practice)

| Original Fifteen board | Current notebook | Trial on Mac | Trial on Ubuntu | Verified trial moves |
| --- | --- | --- | --- | ---: |
| 3 columns × 4 rows · arrows move tiles | 0 moves in 40 s | 17.6 s | 17.4 s | 43 |
| 4 columns × 3 rows · arrows move the gap | 0 moves in 40 s | 15.6 s | 15.4 s | 38 |
| 3 columns × 3 rows · arrows move tiles | 10.4 s on Mac, 10.2 s on Ubuntu | 10.4 s | 10.2 s | 24 |

The old reader expected equal numbers of rows and columns. The trial measures them separately in the game picture, checks for each number and one empty space, then plans slides using the actual width and height. A change in the picture tells it which way an arrow moves a piece. Neither the dimensions nor the arrow convention appear in the instructions. The trial was frozen before either rectangular shuffle was played. [Notebook change](planner.patch) · [Test plan and shuffles](registration.md) · [Frozen build](https://github.com/lucronn/sdcp/commit/273dab8d36e3f914c239d95f11907aaefaf643f0)

I read the numbered pieces against a separate picture of the solved game. Every counted move swapped one tile with the neighboring gap and matched an arrow the organizer accepted. Each rectangle delivered **199 decisions and 796 camera frames per player**. Each trial left the solved board in place for the rest of the clock. Both notebooks produced identical pictures and decisions on all 99 live square turns on each host. On the same recordings of the four Kaggle starter games, all **596 decisions** matched between notebooks. Fifteen is an additional public practice game. These times are game-clock readings. [Mac runs](mac.json) · [Ubuntu runs](ubuntu.json) · [Starter-game and square replay](controls.json) · [Installed package and 934 tests](package.json)

The first Linux workflow archived all its games, then its scorer failed. It expected the instructions to be repeated on every camera packet. The organizer sends them in the opening packet. I fixed the scorer and ran it on those same archives, preserving the original games and clocks. [Original native run](https://github.com/lucronn/sdcp/actions/runs/51960862094) · [Recount on Linux](https://github.com/lucronn/sdcp/actions/runs/51961296698) · [Progress issue](https://github.com/lucronn/sdcp/issues/270)

## Reproduce the measurements

From this directory, use Python 3.12 and the [pinned organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Each command downloads the original camera archives, verifies the published file hashes, reads the tiles and reconstructs both move records for all three boards. The output directory must be new. [Archive sizes and hashes](archives.json)

```sh
python reproduce.py mac ./download-cache ./mac-check
python reproduce.py ubuntu ./download-cache ./ubuntu-check
```

To build the trial, run `python build.py SELECTED_SOURCE_ARCHIVE ORGANIZER_SDK NEW_PACKAGE` with the current [selected release](https://github.com/lucronn/sdcp/releases/tag/maze-camera-one-square). To repeat the compatibility check, restore the [four starter cameras and their original requests](../../mixed-practice-roster/complete-camera/) and use the extracted `square-selected/game` from the Mac archive. [Camera comparison code](controls.py)

```sh
python controls.py SQUARE_SELECTED_GAME RESTORED_STOCK_CAMERA ORGANIZER_SDK SELECTED_PACKAGE TRIAL_PACKAGE NEW_DIRECTORY
```
