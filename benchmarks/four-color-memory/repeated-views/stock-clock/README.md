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

## The flight clock with and without live decisions

I flew the first 30 game seconds of Asteroid Capitalist four times. The released notebook chose its moves live. A second player returned the recorded move only when the picture and frame number matched. I ran live first in one pair and playback first in the other, on the same Linux guest that ran the ten-minute games.

| Run order | Decision CPU, live → playback | Real time, live → playback | Matching controls | Matching delivered pictures |
| --- | ---: | ---: | ---: | ---: |
| Live first | 194 → 6 ms | 40.8 → 44.7 s | 149/149 | 596/596 |
| Playback first | 197 → 6 ms | 40.7 → 42.5 s | 149/149 | 596/596 |

Both comparisons matched all **149 replies, 149 held input states and 596 delivered pictures**. Each flight drew all 600 frames. The last confirmed reading in all four flights was **$540 and 8 ships at 29.8 game seconds**.

With live decisions and playback, the real times were **40.8 → 44.7 seconds** in the first pair and **40.7 → 42.5 seconds** in the reverse order. Playback cut decision CPU time by at least 80% in both orders. Neither run saved the required 3% of real playing time.

The decision clock measures CPU used by the thread choosing the move. The real clock covers the entire 30-second game episode. The organizer also spends time running the game, drawing and delivering pictures and pacing play. The test measures these waits together. The full notebook run and all four short flights used the native JPEG reader.

[Watch the two players](flight-clock.mp4#t=0.75) · [See both clocks](flight-clock.mp4#t=11.1) · [Original camera and timing files](https://github.com/lucronn/sdcp/releases/download/reused-flash-pictures/flight-clock.tar.gz) · [Registered thresholds](https://github.com/lucronn/sdcp/issues/135)

From the repository root, download the [source and notebook](https://github.com/lucronn/sdcp/releases/tag/reused-flash-pictures) and the flight originals into one folder. Run the verification in the practice environment with its pinned dependencies.

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
study=benchmarks/four-color-memory/repeated-views/stock-clock
python "$study/check_flight.py" /path/to/flight-clock.tar.gz /path/to/sdcp-contest.ipynb /path/to/practice-source.tar.gz
```
