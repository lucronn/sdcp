# The board release on four ten-minute games

The released board player passed **2 of 4** ten-minute games on six-core Debian. Its parent passed 2 of 4. The organizer applied **11,368 of 11,996** scheduled replies. Blarglike reached 508.05 game seconds and drew 10,160 of 12,000 frames. Asteroid Capitalist reached 567.7 game seconds and drew 11,353 of 12,000 frames. 622 replies were scheduled after a game ended. 6 reachable slots had no applied reply.

| Game | Parent seconds | Released seconds | Frames / 12,000 | Inputs | Legal skips | Unfilled before end | Scheduled after end |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Off Line | 600 | 600 | 12,000 | 656 | 2,342 | 1 | 0 |
| Blarglike | 563.05 | 508.05 | 10,160 | 1,475 | 1,061 | 3 | 460 |
| Cavebots | 600 | 600 | 12,000 | 222 | 2,776 | 1 | 0 |
| Asteroid Capitalist | 551.9 | 567.7 | 11,353 | 2,836 | 0 | 1 | 162 |

The organizer took 49 minutes 4 seconds of real time. The participant loaded 1 agent and recorded 0 callback errors. Of the replies, 5,189 specified input and 6,179 kept the current input. Both supported saves wrote their expected placeholder. The power trace recorded 196 AC Power samples.

The public competition kit has no numeric score reader for these four games. Its gateway wrote four 0.0 rows. The table measures game time, rendered frames and input receipts.

During the maze, the notebook process averaged 0.035 of one CPU core in the parent run and 0.036 in this run. Chromium’s graphics process averaged 1.53 and 1.56 cores. The external CPU sampler covered 99.6% of this maze run. These measurements combine game loading and play. The earlier recorded-move comparison on Linux measured the effect of taking the player's decision work out of the loop. [Matched maze playback](../../maze-control-clock/)

[First-attempt protocol](registration.md) · [Recomputed measurements](results.json) · [Original guest files](linux-originals.tar.gz) · [Host power samples](power.jsonl) · [Released notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-three-in-a-row)

## Reproduce

Download the tested notebook and run this from the public repository root with Python 3.12.

```sh
python -m pip install nbformat==5.10.4 polars==2.2.0
clock=benchmarks/four-color-memory/sequences/stock-clock
parent=benchmarks/four-color-memory/repeated-views/stock-clock
board=benchmarks/three-in-a-row
python "$clock/verify.py" /path/to/sdcp-contest.ipynb --release "$board" --parent-study "$parent" --study "$board/stock-clock"
```
