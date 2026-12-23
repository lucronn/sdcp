# Checking a ten-minute score in under a second

The released maze player reached **9,102 points** on the Mac. Two pictures 0.2 seconds apart show 123 nutrients on floor 74. The practice organizer recorded an empty raw score and saved 0.0. [Original score strip](best-hud.png) · [Confirmed scores and times](mac-scores.json)

The counters fit in the top 40 rows of a 1,000-row picture. The compact download keeps those full-width RGB pixels, a lookup from each original JPEG to its strip, and the original decision and game receipts. Matching strips are stored once as lossless PNGs. All 2,357 original JPEGs were checked pixel for pixel against the 1,514 distinct strips. The full recording includes the rest of the maze and the final pictures.

| Verify the same 2,999 decisions | Download | Median local check |
| --- | ---: | ---: |
| Full game camera | 505.4 MB | 10.72 s |
| Score strips | 14.5 MB | 0.94 s |

Both checks read the same floor, nutrients and score changes at the same frames. A score counts once two consecutive decision pictures agree and floor times nutrients equals the displayed score. The Mac checked the strips **11.4× faster**. Each format had one warm-up followed by four measured runs in alternating order, each in a fresh Python process. Full pictures were already extracted. The times exclude downloading. [All four pairs](score-timing.json) · [Registered method](https://github.com/lucronn/sdcp/issues/94#issuecomment-7976139694) · [Archive sizes and hashes](archives.json)

Download the score ZIP and the released practice source. From this directory run the command below with Python 3.12+ and Pillow 13.0.0. The output includes both original picture hashes for every new high score. [Score ZIP](https://github.com/lucronn/sdcp/releases/download/headless-maze-clock/mac-score-strips.zip) · [Practice source](https://github.com/lucronn/sdcp/releases/download/faster-first-maze-picture/practice-source.tar.gz) · [Full camera](https://github.com/lucronn/sdcp/releases/download/headless-maze-clock/mac-stock-maze-cameras.tar.zst)

```sh
python strips.py read UNPACKED_PRACTICE_SOURCE mac-score-strips.zip
```

### The same recording on Linux

Two native Linux hosts repeated the Mac test with the same downloads. All twelve pairs across the three hosts returned identical scores and frame numbers. Times cover reading and checking the recording after download and extraction. [Registered Linux test](https://github.com/lucronn/sdcp/issues/94#issuecomment-7976317501) · [Both Linux runs](https://github.com/lucronn/sdcp/actions/runs/51227669172)

| Host | Full camera | Score strips | Speedup |
| --- | ---: | ---: | ---: |
| [Mac M4](score-timing.json) | 10.72 s | 0.94 s | 11.4× |
| [x86-64 Linux](score-timing-x86_64.json) | 16.89 s | 1.59 s | 10.6× |
| [ARM64 Linux](score-timing-aarch64.json) | 18.74 s | 2.09 s | 9.0× |

### Recording the score during play

A fresh one-minute Mac run wrote the scoreboard directly to a **1.43 MB ZIP**. The 237 distinct full JPEGs for those decisions occupied **108.5 MB** in the independent recording. The direct recorder kept the standard practice diagnostics and wrote no full decision-picture directory. All 299 decision pictures and commands matched the earlier game. Every crop matched the source JPEG pixels, including the two readings of **120 points on floor 8**. [Capture and directory inventory](live-score-minute.json) · [Download the minute](https://github.com/lucronn/sdcp/releases/download/headless-maze-clock/live-score-minute.zip)

All 299 replies were accepted. Seven landed one game frame (50 ms) earlier or later than in the earlier run, first seen at decision frame 72. The strict comparison of input timing therefore failed. [Registered test](https://github.com/lucronn/sdcp/issues/94#issuecomment-7976380499) · [Comparison code](live_capture.py)

From the public repository root, use the staged practice kit and a new output directory. The capture command writes `RUN/score-strips.zip` after the organizer has saved the full decision log and game receipts. [Capture command](../../flight-closing/stock-clock/capture.py)

```sh
python benchmarks/flight-closing/stock-clock/capture.py STAGE RUN --game blarglike --minutes 1 --score-strips-only
```
