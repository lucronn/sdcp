# Replaying the image reader built by Kaggle

Kaggle built six libraries in private version 1 of the [selected notebook](https://github.com/lucronn/sdcp/releases/download/maze-camera-one-square/sdcp-contest.ipynb). The [version receipt](hosted.json) records the returned notebook, settings and the ordinary one-row save output. The [binary manifest](readers.json) identifies the exact six files. Their [41 KB download](https://github.com/lucronn/sdcp/releases/download/maze-camera-one-square/kaggle-v1-native-readers.tar.gz) contains only libraries compiled from the public notebook.

The comparison uses the 200-second November 12 recording from [the original reader experiment](../). The frozen checks require all 999 issued moves and visual states to match the original Ubuntu run, 94 individually recovered square images to match down to the byte, and 58 full-size RGB reads. At frame 876, the expected square contains the stairs. [Watch the original encounter](../../../../../../media/practice-demos/maze-camera-resolution/one-square.mp4) · [Issue 269](https://github.com/lucronn/sdcp/issues/269)

## What ran

On Ubuntu, the saved reader reproduced **999 of 999 moves** and every recorded board, HUD and terrain reading. It used the smaller reader on 946 turns. All 94 individually recovered squares matched the archived images byte for byte, including the stairs at 43.8 seconds. It read the full-resolution picture 58 times. The pictured score peaked at 192. [Linux measurement](linux.json) · [Completed native run](https://github.com/lucronn/sdcp/actions/runs/51958834472)

The game mapped the Kaggle JPEG and change-grid libraries. All six downloaded libraries loaded on Linux. The first replay matched the game, then failed when the verifier treated a function pointer as a library handle. The completed run checked the function address against the executable memory mapping of the downloaded JPEG library. [First run](https://github.com/lucronn/sdcp/actions/runs/51958717962)

## Reproduce on Linux x86-64

Use Python 3.12 with the public practice requirements, zstd and libjpeg.so.8. From the repository root, run the following commands in a fresh environment.

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/maze-reserves/visible-charge/last-point/reduced-camera/kaggle/replay_native.py /tmp/kaggle-reader-game /tmp/kaggle-reader-assets
```

The script reconstructs the exact notebook returned by Kaggle from publicly released bytes, extracts its 25 Python modules, and installs the six downloaded binaries. It checks the original picture hashes and feeds the pictures through the ordinary contest player. After replay it checks the JPEG library actually mapped in that Python process, then tests whether all six shared libraries load. The output directory contains the per-frame states, individual tile digests and a result file. Timings from the instrumented replay do not measure speed.

The account holder can use `check_hosted.py --retain-notebook --retain-helpers` on the exact private version, then run `collect.py PACKAGE HOSTED EXPORT` to compare the notebook, saved Parquet and the binary archive with the published receipts.

## Four-game practice

The Kaggle download ran through the organizer's normal Mac entry. Across four 30-second games, **596/596 original pictures and moves matched** the selected release's practice. For all 592 moves with a following observation, the receipt and execution frame also matched. Both runs drew 600 frames per game. [Mac results and archive digest](mac-stock.json) · [Recorded circuit](https://github.com/lucronn/sdcp/releases/download/maze-camera-one-square/mac-kaggle-v1-stock.tar.gz)

| Public game | Visible result on both runs |
| --- | --- |
| Off Line | 168 points |
| Blarglike | 20 points |
| Cavebots | 29 seconds |
| Asteroid Capitalist | 540 dollars |

`stock_circuit.py play PROJECT KIT WORK CACHE` runs the same notebook for 30 seconds per public game through the organizer's practice driver on Mac. `PROJECT` contains `practice_notebook.py` and `KIT` is the pinned public organizer kit. Pass `--returned-notebook FILE` to use the original private download. Otherwise the command reconstructs the byte-identical file from the public notebook. This practice builds Mac libraries.

To recheck the two recorded circuits, use a fresh work directory. The command downloads both archives, compares every picture and move, and checks the frame on which the organizer received and executed each acknowledged move with matching controls.

```sh
python benchmarks/maze-reserves/visible-charge/last-point/reduced-camera/kaggle/stock_circuit.py verify-records /tmp/kaggle-reader-assets /tmp/kaggle-stock-records
```
