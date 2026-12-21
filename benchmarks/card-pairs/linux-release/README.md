# Two shuffles in a Linux browser

I replayed two one-minute practice shuffles in a fresh Debian 13 ARM64 browser. The previous notebook found 2 of 5 pairs in November and 1 of 5 in December. The same scorer credited the new player with 5 of 5 by 32.4 s and 4 of 5 by 33.4 s, respectively. [Watch November side by side](same-shuffle.mp4) · [Registered experiment](https://github.com/lucronn/sdcp/issues/91)

| Shuffle and player | Linux pairs | Last Linux match | Mac pairs | Last Mac match | Linux replies |
| --- | ---: | ---: | ---: | ---: | ---: |
| [November, previous](parent-known/replay.mp4) | 2 / 5 | 21.6 s | 2 / 5 | 21.6 s | 299 / 299 |
| [November, selected](trial-known/replay.mp4) | 5 / 5 | 32.4 s | 5 / 5 | 32.4 s | 299 / 299 |
| [December, previous](parent-fresh/replay.mp4) | 1 / 5 | 6.4 s | 1 / 5 | 6.4 s | 299 / 299 |
| [December, selected](trial-fresh/replay.mp4) | 4 / 5 | 33.4 s | 5 / 5 | 33.4 s | 299 / 299 |

The release missed the registered Linux card criteria. The organizer received 1,196 of 1,196 replies. [Per-game results](card-results.json) · [Mac comparison](../brief-faces/README.md)

On each one-minute board the scorer required two matching card faces, then two empty squares in their places. It checked the original organizer JPEGs at 20 pictures per second. The organizer wrote zero for each game and supplied no raw score. The pair counts above come from the pictures. [Original November control](parent-known/capture.tar.gz) · [November changes](trial-known/capture.tar.gz) · [Original December control](parent-fresh/capture.tar.gz) · [December changes](trial-fresh/capture.tar.gz)

## The pair the scorer missed

The player made all 299 of the same moves as on the Mac. At 25.30 and 25.35 seconds both Linux cards showed an orange bus. Each matched the Mac picture in the same square. The two Linux prints differed just enough from each other to fail the scorer’s face comparison. Both squares cleared at 26.20 seconds. The registered Linux result stays at four. [Watch from the second click](trial-fresh/replay.mp4#t=24.2) · [Original frames and measurements](bus-evidence.json)

![Two orange buses at 25.30 seconds and their empty squares at 27 seconds](linux-buses.png)

## One missing font package

The notebook rebuilt byte-for-byte inside the guest. On the first source run two tests failed to read a printed five and its tile board. Installing Debian’s DejaVu fonts made all eight numbered-tile tests and all 491 source tests pass. The selected notebook stayed byte-identical. [First run](initial-suite.txt) · [Full suite with fonts](suite.txt) · [Linux build and font versions](linux-build.json)

## Reproduce the picture check

From the repository root, run the following with Python 3.12 or newer, NumPy, Pillow, Polars, FFmpeg and ffprobe.

```sh
python benchmarks/card-pairs/linux-release/check_cards.py benchmarks/card-pairs/linux-release .
```

Each selected game's archive uses its same-seed control as a base. The checker verifies their digests, rebuilds the original JPEG stream, reads the controls and the score Parquet, and checks matching faces, empty squares, film clocks and side-by-side images. [Registered order and criteria](registration.md) · [Linux launch receipts](card-launches.json) · [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/card-between-decisions)

## The stock organizer’s full schedule

The selected notebook played 38m 20.3s of the scheduled 40 game minutes on Debian ARM64. The organizer applied **11,497 of 11,996 scheduled replies** from one participant in 46m 08s. Both notebook save layouts wrote the expected placeholder. [Original four-game output](stock/gateway/gga_run_details.json)

| Public game | Game seconds | Applied / scheduled | Raw score | Parquet score |
| --- | ---: | ---: | ---: | ---: |
| Off Line | 600 | 2,999 / 2,999 | Unavailable | 0 |
| Blarglike | 600 | 2,999 / 2,999 | Unavailable | 0 |
| Cavebots | 600 | 2,999 / 2,999 | Unavailable | 0 |
| Asteroid Capitalist | 500.3 | 2,500 / 2,999 | Unavailable | 0 |

Asteroid Capitalist reached 500.3 of 600 game seconds before the organizer’s 840-second allowance expired. Its log lists 2,501 steps and its cadence counter records 2,500 applied replies. The browser drew 10,005 of 12,000 frames, with zero recorded input timeouts or browser relaunches. The Mac hosting the guest entered low-power sleep for 54m 44s during this game and resumed on AC power. This first run cannot isolate the notebook’s contribution to the slowdown. [Host power events](host-power-events.txt)

The stock roster missed the registered criteria. See the game-specific reasons in the scorecard. [Verified game-by-game timings and delivery](stock-results.json) · [Original score file](stock/gateway/submission.parquet) · [Linux runtime](stock/machine.json) · [Check the results](check_stock.py)
