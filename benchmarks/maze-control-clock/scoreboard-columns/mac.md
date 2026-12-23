# Reading the same maze scoreboard with fewer crops

The game shows a battery, nutrients, a floor and a score across the top of its camera. In one two-minute game the released player made 25,697 small crops to locate the marks and another 3,175 to read the digits. The new player finds the bounds of every run of ink in one pass over the existing mask, then uses the same digit reader.

| Mac M4, median of four pairs | Released player | New player | CPU saved |
| --- | ---: | ---: | ---: |
| Read all 599 preloaded scoreboard strips | 154.20 ms | 62.55 ms | 59.4% |
| Make all 599 decisions from the full original JPEGs | 2.398 s | 2.287 s | 4.7% |
| 95th-percentile decision | 6.56 ms | 6.14 ms | 6.4% |

Both players saw the same 599 February pictures in the same order. The four measured pairs alternated which player ran first. Each measurement ran in a fresh process and each player had a separate warm-up. The complete-player clock includes the normal JPEG decode and decision. This experiment measures the participant's CPU time. The organizer's real-time clock is a separate measurement. [Every turn and all four timing pairs](timing-mac.json) · [Registration](registration.md)

Across 1,449 original pictures from February, March and August, all 103,610 ink rectangles and every decoded scoreboard matched. Both notebooks also reproduced the 2,999 recorded January controls and all 1,797 held-out controls. The released suite passed 695 tests and the new suite passed 698. [Picture and control measurements](fidelity-mac.json) · [Frozen source change](reader.patch) · [Linux timing and fidelity run](https://github.com/lucronn/sdcp/actions/runs/51236849482)

## Try the measured notebook

[Download the experimental notebook](https://github.com/lucronn/sdcp/releases/download/maze-scoreboard-columns-trial/sdcp-contest.ipynb) · [Download its reproducible source](https://github.com/lucronn/sdcp/releases/download/maze-scoreboard-columns-trial/practice-source.tar.gz) · [Original Ubuntu timings](https://github.com/lucronn/sdcp/releases/download/maze-scoreboard-columns-trial/ubuntu-timings.zip) · [Stock game outputs and both saves](https://github.com/lucronn/sdcp/releases/download/maze-scoreboard-columns-trial/stock-compatibility.tar.zst) · [Release file sizes and SHA-256](downloads.json)
