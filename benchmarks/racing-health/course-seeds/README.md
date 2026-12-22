# Three layouts for the same racer

Changing the practice date changed the gateway seed. The obstacles stayed put. Off Line resets its own course seed to 20260927 every time a race starts. I checked the original July and September pictures. The same orange square appears at 1.2 seconds and the same four appear at 2.0 seconds. [Compare the two archived starts](three-layouts.mp4#t=2) · [Photographs and coordinates](previous-stock.json) · [Public game’s generator](https://github.com/YohanJaya/generalist-gaming-agent/blob/f610df2b725f7e4cbb3c44183455a10e7abed0c7/assets/Racing/off-line/web_build/src/js/script.js#L24-L31)

The practice runner now accepts an obstacle seed. It stages a separate copy of the public game, changes one number in that copy and uses the usual participant and gateway. All four races below used gateway seed 3987577535, the same released driver, the same game instructions and a 30-second clock. Each race drew 600 frames and answered every scheduled turn. The organizer returned a null raw score and saved 0.0 in each Parquet row. The points in the table come from the last delivered game picture at 29.8 seconds.

| Run | Obstacle seed | Visible points | Replies |
| --- | ---: | ---: | ---: |
| Stock | 20260927 | 169 | 149/149 |
| Practice A | 314159 | 156 | 149/149 |
| Practice B | 271828 | 167 | 149/149 |
| A again, from ZIP | 314159 | 156 | 149/149 |

All 149 controls and decision pictures matched on the repeat. In the first six seconds, an independent pixel check distinguished stock from A in 22 of 28 pictures, stock from B in 24, and A from B in 21. The car stayed alive in all four races. [Watch the scores](three-layouts.mp4#t=16) · [Per-frame comparisons](results.json) · [Four original practice runs](https://github.com/lucronn/sdcp/releases/download/distinct-racing-layouts/four-layout-runs.tar.zst)

## Run a course

Extract the practice source. Supply the released contest notebook and your public competition ZIP or unpacked SDK directory. Use a new output directory for each run. Omitting the course option starts the stock game. [Download the practice runner](https://github.com/lucronn/sdcp/releases/download/distinct-racing-layouts/practice-source.tar.gz) · [Download the driver](https://github.com/lucronn/sdcp/releases/download/visible-gate-approach/sdcp-contest.ipynb)

```sh
uv run practice_notebook.py sdcp-contest.ipynb layout-a \
  --official generalist-gaming-agent.zip --game off_line --minutes .5 \
  --practice-date 2026-07-23 --racing-course-seed 314159 --hash-frames
```

The underlying SDK and original game assets stay intact. The runner writes the layout seed and both game script hashes to `practice.json` under `practice_racing_layout`. It keeps the custom layout’s score in points and withholds the stock reference ratio. The repeated ZIP test used all 102 pinned runtime files repacked together. The original SDK files and the ZIP were rechecked after play.

The first version could identify the stock opening from three photographs. The new layouts had too few obstacles in those same views. The released runner checks four later pictures if it needs them. On a second Linux worker it identified both layouts in the normal receipts, and repeated **298 of 298** decisions and decision pictures. All 550 package tests passed. [Opening measurements](readbacks.json) · [Two confirmation runs](https://github.com/lucronn/sdcp/releases/download/distinct-racing-layouts/two-readback-runs.tar.zst) · [Linux confirmation](https://github.com/lucronn/sdcp/actions/runs/51035973724)

## Verify the runs

With Python 3.12, a C compiler, libjpeg, patch and zstd, install the publishing checkout’s practice requirements. Run the following from its root. The verifier rebuilds the practice source and contest notebook, fetches the original camera archives, checks the score rows and recomputes the obstacle boxes from the JPEGs. [Registered test](registration.md) · [Capture job](https://github.com/lucronn/sdcp/actions/runs/51034933806) · [Archived files and checksums](archive.json)

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/racing-health/course-seeds/verify.py /tmp/verify-racing-layouts
```
