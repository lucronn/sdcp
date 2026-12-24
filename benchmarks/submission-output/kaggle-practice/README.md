# Four public games on Kaggle CPU

This private practice notebook runs the selected player against the organizer’s four public games for ten game minutes each. Each game keeps its original wall allowance. The participant receives the same observations and sends replies through the competition’s inference server. An independent observer retains selected pictures after delivery. This is an unscored practice run. [Registered conditions and earlier Linux clocks](https://github.com/lucronn/sdcp/issues/94#issuecomment-8024881813)

## Run it

Install the Kaggle CLI and sign in with an enrolled account. From this directory, stage a new upload and check its metadata before starting the private CPU run.

```sh
python3 build.py ./upload --owner YOUR_KAGGLE_ACCOUNT
kaggle kernels push -p ./upload
```

The builder checks the current public release and its companion source archive. It includes the exact contestant notebook, the runtime files from that release and 102 hashes for the organizer’s public SDK and games. The recorder installs the bundled Chromium and Python packages offline. The selected contest notebook is available from the [project README](../../../README.md).

To verify an exact run, save the JSON printed by the builder as `kernel.json` and add the numeric `version` returned by Kaggle. The two output files come from that same version.

```sh
python3 hosted.py ./upload VERSION
kaggle kernels output OWNER/KERNEL/VERSION -p ./download
python3 review.py ./download kernel.json
```

The verifier reads the original Parquet, organizer counters, server log and per-turn camera receipts. A game qualifies at 600 seconds, 12,000 drawn frames and at least 99% of 2,999 scheduled replies, with no input error, replay, timeout or browser restart. A legal skip counts as an applied reply. The game’s raw score, its submitted practice row and the score read from its pictures are reported separately. The median and 95th-percentile reply times cover request construction through receipt of the answer. The browser can render during that interval.

`python3 -m unittest test_review` recalculates the published clocks, drawn frames and applied replies from both earlier Linux archives. It also checks an interrupted recording. Finished observation rows and matching pictures survive an interruption even when the organizer has not written its score file.

The [archived upload](https://github.com/lucronn/sdcp/releases/tag/kaggle-public-games-20261224) includes the exact practice notebook, release hashes and source digest from the private run. To compare those files with the selected contestant download, run `python3 reproduce.py ORIGINALS CONTEST_RELEASE --inputs-only`. The result reports the number of executable cells, runtime files and pinned public files. Python 3.12 or later and Polars are required for the scorecard checks. Rendering the optional time-lapse also requires Pillow and FFmpeg.
