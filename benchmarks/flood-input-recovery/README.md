# Recovering when Flood misses a click

In Simon Tatham’s *Flood*, each click changes the colour of the connected area at the top left. Fill the board before the move limit. The previous player treated an unchanged picture as a reason to wait, even after the organizer said its click had failed. The trial checks that receipt. If the picture still supports the same move, it retries. [Watch both players on the same board](refused-click.mp4)

| Board | What happened to click three | Previous player | Trial player | Clean game, both versions |
| --- | --- | --- | --- | --- |
| 8 × 8, seed 643309 | The test sent an out-of-bounds copy. The organizer refused it. | 2 moves, then 10 waits | Finished in 12 of 15 moves | 12 moves |
| 10 × 10, seed 643327 | The test substituted a skip and returned the organizer’s local notice. | 2 moves, then 10 waits | Finished in 15 of 19 moves | 15 moves |

I registered both boards before opening them. Each case was played once. In both interrupted games the trial retried on the next picture, 0.2 seconds later on the game clock. Every accepted click matched the clean run, both in coordinates and in the resulting board. An independent reader checked each square and read the game’s own move counter. The replay slows playback and holds the last picture from the previous player after its tenth wait. [Test plan](protocol.md) · [Per-game results](boards.json) · [Original observations, actions and delivery receipts](observations.tar.xz) · [8 × 8 finish](finish-8.jpg) · [10 × 10 finish](finish-10.jpg)

### Why I held the update

Both versions returned 596 of 596 scheduled replies on Mac. The previous Linux run returned 596. The trial returned **595 of 596**. In the maze game, its reply at frame 512 took 164.8 ms. The organizer recorded the accepted action and skipped the next decision point. I kept the previous contest notebook selected on both machines. The four-game controls were the preceding first runs of that exact version. [Timing and scores](qualification.json) · [Selected versions](selection.json) · [Previous public practice controls](../pictured-toggle-puzzle/tile-diagrams/finish/current-player/)

All 406 source tests passed on each host. The two notebooks reproduced the recorded decisions in all eight puzzle games when replayed on Mac and Linux. Both Linux notebook-save layouts produced the expected placeholder. A six-second race through the unmodified public gateway returned 29 replies. These measurements come from local contest practice. [Mac action replay](mac-replays.json) · [Linux action replay](linux-replays.json) · [Stock gateway output](retained-stock/) · [Open experiment](https://github.com/lucronn/sdcp/issues/66)

### Reproduce the measurements

From this directory, use Python 3.11 or newer with Pillow, NumPy and Polars. The counter check uses Tesseract with English data. The movie check uses FFmpeg and ffprobe.

```sh
python build_trial.py /tmp/flood-trial.ipynb
cmp candidate.ipynb /tmp/flood-trial.ipynb
python counters.py | diff -u counters.json -
python board_results.py | diff -u boards.json -
python audit.py | diff -u qualification.json -
python release.py | diff -u selection.json -
python check_movie.py | diff -u movie.json -
```

To repeat live play, supply the organizer’s public competition ZIP in a practice environment with its Python dependencies and Playwright Chromium installed. Use a new output path. The included game bundle contains the upstream licence.

```sh
python play.py /path/to/generalist-gaming-agent.zip reproduce/practice_notebook.py candidate.ipynb /tmp/flood-games
```

[Simon Tatham’s Portable Puzzle Collection](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/) · [Game files and licence](upstream.tar.xz) · [Kaggle competition](https://www.kaggle.com/competitions/generalist-gaming-agent)
