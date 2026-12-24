# Which notebook does practice actually run?

The current practice notebook starts only the game readers it needs. On two independent Ubuntu workers, the organizer received its first Frogger move in 65 ms at the median, down from 123 ms. Both notebooks repeated 596 standard game controls and pictures on each host. The selected digest begins with `5898db14e4b3`. [Selected release](https://github.com/lucronn/sdcp/releases/tag/first-matching-reader) · [Qualification](../../decision-timing/first-matching-reader/)

This release also ran as a private Kaggle CPU notebook with the competition input. All 26 cells matched the published notebook, all six native helpers compiled and the ordinary save produced its expected placeholder. [Kaggle receipt](../../decision-timing/first-matching-reader/kaggle-save.json) · [Saved file](../../decision-timing/first-matching-reader/kaggle-save.parquet)

The [current practice launcher](../../decision-timing/missed-reply-clocks/#run-it) retains a fixed-size clock for missed camera updates. The same selected notebook runs through it.

The original handoff study below compared the Hextris camera release with an older local maze notebook. [Original study release](https://github.com/lucronn/sdcp/releases/tag/exact-puzzle-thumbnail)

From this publishing checkout, sync the contest workspace before starting practice. The command reads the project's public selection, verifies the release asset and installs the notebook under its SHA-256. The local practice entry is `runs/verified-notebooks/current.ipynb` in the contest workspace. Older versions stay in `by-sha256`. Use `--check` for a read-only comparison.

```sh
python3 benchmarks/submission-output/sync_notebook.py ../generalist-gaming-agent
python3 benchmarks/submission-output/sync_notebook.py ../generalist-gaming-agent --check
```

For the December 23 rehearsal, rebuild the selected release from its published source, run both Kaggle save layouts on Ubuntu and use the practice entry for four 30-second games with one participant. On the Mac use the owner's original competition ZIP. Preserve both the raw organizer score and the saved numeric value for every game. [Frozen release and source](release.json) · [Organizer's submission procedure](https://www.kaggle.com/competitions/generalist-gaming-agent/data)

The Mac ZIP matches the size and checksum published for Kaggle's current public dataset, version 11. Its 725 files expand to 774,318,621 bytes. All 102 runtime files used by the Ubuntu rehearsal were byte-identical to their counterparts in the ZIP. To check another download with Python 3.11 or newer, run `python3 check_kit.py PATH_TO_ZIP` from this directory. [Dataset check](kit.json) · [Local entry and runtime comparison](workspace.json)

## Results

Each game ran for 30 seconds, drew 600 frames and scheduled 149 replies. One process loaded the notebook for all four games on the Mac and one did the same on Ubuntu. Both hosts answered every scheduled turn. The public SDK returned no raw score and saved 0.0 for each game. Kaggle computes leaderboard scores in its own 32-game rerun. [Mac measurements](mac.json) · [Ubuntu measurements](ubuntu.json) · [Kaggle evaluation](https://www.kaggle.com/competitions/generalist-gaming-agent/data)

Both Linux save layouts executed all 25 notebook cells and loaded six native helpers. Each produced one Parquet row, `placeholder` with score `0.0`. The same notebook subsequently played Off Line, Blarglike, Cavebots and Asteroid Capitalist. The replay aligns their opening camera frames. The green label in each panel shows the reply recorded for that frame. [12-second replay](quartet.mp4) · [Archived original inputs and save outputs](archives.json)

The first Ubuntu run completed all four games and both saves. A second retained the participant's original server log. One subsequent worker hit GitHub's anonymous API rate limit before it could install the notebook. Using the runner's existing GitHub CLI session fixed that lookup. The fresh worker reproduced the second worker's entire measurement, including the six native helpers in each save, both placeholders, game clocks, reply counts and seeds. [First rehearsal](https://github.com/lucronn/sdcp/actions/runs/51390997490) · [Second rehearsal](https://github.com/lucronn/sdcp/actions/runs/51391155441) · [Rate-limit failure](https://github.com/lucronn/sdcp/actions/runs/51391403136) · [Verified recovery](https://github.com/lucronn/sdcp/actions/runs/51391539341)

To repeat the measurements from this directory, extract the `mac.zip` and `ubuntu.zip` release assets into separate folders. The report reads their original Parquet files, frame-numbered commands and participant logs. The movie generator checks every pictured frame against the digest recorded at decision time.

```sh
python3 report.py mac/circuit --check mac.json
python3 report.py ubuntu/circuit --saves ubuntu/saves --check ubuntu.json
python3 film.py mac/circuit replay.mp4
```
