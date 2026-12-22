# The released picture reader on four ten-minute games

The released contest notebook passed **2 of 4** ten-minute games on six-core Debian. Its parent passed 3 of 4 on the same profile. The organizer applied **11,570 of 11,996** scheduled replies.

Blarglike hit the real-time limit at 563.05 game seconds, 36.95 seconds short of ten minutes. 185 replies were scheduled after Blarglike stopped. Asteroid Capitalist hit the real-time limit at 551.9 game seconds, 48.1 seconds short of ten minutes. 241 replies were scheduled after Asteroid Capitalist stopped.

| Game | Game seconds, parent → current | Frames / 12,000 | Replies / 2,999 | Non-skip replies | Legal skips |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off Line | 600 → 600 | 12,000 | 2,999 | 656 | 2,343 |
| Blarglike | 600 → 563.05 | 11,261 | 2,814 | 1,634 | 1,180 |
| Cavebots | 600 → 600 | 12,000 | 2,999 | 222 | 2,777 |
| Asteroid Capitalist | 599.45 → 551.9 | 11,037 | 2,758 | 2,758 | 0 |

One participant served all four games in 50m 20s of real time. It recorded 0 callback errors. Both supported notebook saves wrote the expected placeholder. Of the applied replies, 5,270 specified input and 6,300 told the game to keep its current input. The public organizer returned no raw game scores and wrote four 0.0 rows.

The organizer applied every reply due before play stopped. All 426 missing replies fell after the two cutoffs. The host showed AC power in 189 of 201 readings. All 12 battery readings occurred during Asteroid Capitalist, from 15:05:33 to 15:08:21 UTC. The parent run was on AC throughout its sampled readings. The flight times therefore include a change in host power. [Host power samples](power.jsonl)

Only the Simon reader changed across the 21 executable cells in the two downloads. In the earlier 30-second maze comparison, all 149 moves and decision pictures matched and both players reached 20 points on screen. In the full maze runs the player averaged 0.032 and 0.035 of one CPU core. Chrome’s graphics process averaged 1.59 and 1.53 cores. Those averages do not isolate the cause of a different finish time. [Short maze run](../results.json) · [Build identities](../builds.json)

[Download the tested notebook](https://github.com/lucronn/sdcp/releases/tag/reused-flash-pictures) · [Parent’s original clocks](../../sequences/stock-clock/) · [Current organizer archive](linux-originals.tar.gz) · [Recomputed game results](results.json)

The verifier recorded the following failed checks.

- Blarglike. duration differs from registry, wall cap reached or unverified, fewer than 99% of scheduled decisions have an applied reply, organizer did not draw every scheduled frame.
- Asteroid Capitalist. duration differs from registry, wall cap reached or unverified, fewer than 99% of scheduled decisions have an applied reply, organizer did not draw every scheduled frame.

## Reproduce the full run’s measurements

Download the tested notebook from the release. From this public repository, run the following commands with Python 3.12.

```sh
python -m pip install nbformat==5.10.4 polars==2.2.0
previous=benchmarks/four-color-memory/sequences/stock-clock
release=benchmarks/four-color-memory/repeated-views
python "$previous/verify.py" /path/to/sdcp-contest.ipynb --study "$release/stock-clock" --release "$release" --parent-study "$previous"
```

The verifier checks the notebook, both guest archives, the original organizer and browser, each game's seed and order, the participant's replies and both saved files. All four games used the organizer's default public course on one six-core ARM64 Debian guest. These are local practice results. [First-attempt registration](https://github.com/lucronn/sdcp/issues/94#issuecomment-7954271024)
