# Reading one square of the maze

On 999 recorded turns, the trial used **13.1% less decision CPU on Mac and 15.0% less on Ubuntu**. All 3,397 decisions across the three recordings matched the selected notebook on each host. Two other implementations paid too much for full-size fallbacks. [Watch the staircase at 43.8 seconds](https://lucronn.github.io/sdcp/#replay-e6189016125389b2) · [Registered thresholds](registration.md) · [Ubuntu clocks](https://github.com/lucronn/sdcp/actions/runs/51943939494)

### What the player actually reads

The organizer sends the same 1600 × 1000 JPEG to each player. The trial reads the top 40 rows at the original size for the counters, then decodes the board at 800 × 500. If the stairs disappear at half size, it can check one 24 × 24 square in the current original picture. The previous stair location tells it where to look. The original color reading must confirm the stairs. Menus, floor changes and unresolved pictures use the full board.

At 43.8 seconds on floor 7, the smaller picture classified the stairs as a wall. The original square still showed stairs. On the primary recording the player made **783 → 58 full-size RGB reads**, with 94 exact single-square checks. Decoded RGB returned by the instrumented helpers fell from **3.76 GB to 1.30 GB**. These counts measure local decoder output. Both players received every original JPEG. [Original read counts](release-reads.json) · [Trial reads and tile hashes](tile-reads.json) · [Original game camera](https://github.com/lucronn/sdcp/releases/download/maze-visible-charge/mac200-decisions.zst)

### Every recorded game

CPU is process time inside the ordinary agent step, including the board reading and choice of move. The November 12 results use the median of four runs per build in alternating order. November 16 and 17 each use a single held-out pair on each host. Both November 16 runs improved total CPU and had a slower 95th-percentile decision. The November 12 p95 gate was registered in advance. Scores below are the peak printed in the recorded game. [Raw times, decisions and pictures](https://github.com/lucronn/sdcp/releases/tag/maze-camera-one-square) · [Summaries for each host](results.json)

| November board | Host | Turns | Whole-decision CPU, previous → trial | CPU saved | p95 per decision | Pictured peak |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 12 | Mac | 999 | 3.243 → 2.817 s | 13.1% | 4.67 → 4.22 ms | 192 |
| 12 | Ubuntu | 999 | 6.310 → 5.365 s | 15.0% | 9.60 → 8.71 ms | 192 |
| 16 | Mac | 1,199 | 3.716 → 3.424 s | 7.9% | 4.60 → 5.32 ms | 468 |
| 16 | Ubuntu | 1,199 | 7.132 → 6.232 s | 12.6% | 8.89 → 9.12 ms | 468 |
| 17 | Mac | 1,199 | 3.931 → 3.306 s | 15.9% | 4.86 → 4.15 ms | 910 |
| 17 | Ubuntu | 1,199 | 7.711 → 6.223 s | 19.3% | 9.76 → 8.29 ms | 910 |

### Where the first designs lost time

Each value is total CPU in seconds / 95th percentile in milliseconds on the primary 999 turns. The first trial reread the full picture when a stair just missed its brightness threshold. Moving the full-size header read earlier helped the total, but the most expensive decisions still had to read the whole board twice. The third build samples the original square before attempting that fallback. [First patch](first.patch) · [Header-first patch](second.patch) · [One-square patch](tile.patch) · [Frozen notebook identities](builds.json)

| Implementation | Mac | Ubuntu |
| --- | ---: | ---: |
| Selected full-size board | 3.243 / 4.67 | 6.310 / 9.60 |
| Half size, full fallback | 3.352 / 7.86 | 6.345 / 14.35 |
| Check the header first | 3.204 / 7.81 | 6.065 / 14.70 |
| Recheck one original square | 2.817 / 4.22 | 5.365 / 8.71 |

The trial matched every tool and parameter, eligible 600-cell board, printed HUD, terrain reading and terrain correction in these replays. The pixel checks also compared ten original headers, ten normalized half-size boards and 94 single-square crops, including border cells. With the native JPEG helper absent or replaced by the previous library, 13 further camera samples produced identical boards and counters. The packaged notebook passed 931 installed Mac tests. [Pixel check](pixels.py) · [Portable-reader records](portable.json) · [Installed package](package.json)

### Reproduce the comparison

Download the two replay evidence archives from the release and unpack both into one empty directory. Run `python aggregate.py DIRECTORY results.json` from this study. It recomputes timing from every decision and compares the raw board, HUD, terrain and action ledgers. To time your own host, install the [pinned organizer dependencies](../../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) and run `python measure.py NEW_RUN CACHE nov12` from this directory. Use `nov16` and `nov17` in separate new directories for the two held-out cameras. Each run verifies the source, reconstructs the executable notebook and checks the original JPEG hashes. [Archive hashes](replay-archives.json) · [Notebook builder](build.py) · [Qualification issue](https://github.com/lucronn/sdcp/issues/264)

The November 18 live comparison is running on Mac and Ubuntu. The previous public notebook remains selected during qualification. [Frozen fresh-game criteria](https://github.com/lucronn/sdcp/issues/264#issuecomment-8092375282) · [Native organizer run](https://github.com/lucronn/sdcp/actions/runs/51944379778)
