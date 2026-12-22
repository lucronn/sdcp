# The key went through

The October flight ends with a helpful instruction. The released pilot ignored “Press Space to retry” for the last 13.6 seconds of the game. I taught a trial to read the prompt and tried the course again. [Watch the 20-second comparison](https://lucronn.github.io/sdcp/#replay-735d7ea7d3701133)

| October practice | Released pilot | Retry trial |
| --- | ---: | ---: |
| Gates in the first flight | 5 | 5 |
| First Game Over | 31.20 s | 31.20 s |
| Restart key received by organizer | — | 31.45 s |
| Gates in a second flight | 0 | 0 |
| Final printed score | 77 | 77 |
| Scheduled decisions answered | 224 / 224 | 224 / 224 |

The pilots made the same 156 decisions and saw the same 624 pictures through the crash. The trial read Space beside “to retry” on two consecutive pictures. It requested the key at 31.40 seconds. The organizer acknowledged it on the next frame, a quarter-second after impact. The next input report included Space and W. One report later, only W was down. [Jump to the key receipt](https://lucronn.github.io/sdcp/#replay-735d7ea7d3701133?t=9.6)

I checked all 268 camera pictures from the acknowledged key through the end of the recording. Every one showed Game Over. The only readable score was 77. There was no score reset, second flight, or additional gate. October had to produce eight seconds of second flight and at least one gate to earn the other course comparisons. I kept the released notebook. [Camera and control measurements](results.json) · [Release decision](selection.json) · [Registered thresholds](https://github.com/lucronn/sdcp/issues/118)

The player got the key from the organizer’s brief and used the existing font-based reader to find the matching instruction. Its game inputs were the ordinary camera, brief, game clock and held keys. A separate scorer checked motion, passage through each gate, and the photographed Game Over screen. The practice organizer saved 0.0 for both players and supplied no raw game score. [Exact player change](pictured-retry.patch) · [539 source tests](trial-tests.txt) · [Game and license](../#what-the-player-sees)

[Full released flight](https://github.com/lucronn/sdcp/releases/download/single-opening-flight/october-released-flight.mp4) · [Full retry trial](https://github.com/lucronn/sdcp/releases/download/pictured-flight-retry/october-retry-trial.mp4) · [All 1,792 original JPEGs, inputs, organizer results and Parquet](https://github.com/lucronn/sdcp/releases/download/pictured-flight-retry/pictured-retry-flights.tar.zst) · [Frozen trial notebook](https://github.com/lucronn/sdcp/releases/download/pictured-flight-retry/pictured-retry-trial.ipynb)

## Reproduce the comparison

The verifier rebuilds both notebooks, compares the new released flight with the [earlier October recording](https://github.com/lucronn/sdcp/releases/tag/single-opening-flight), checks the full-speed movies against the original camera and reproduces the gate counts, retry receipt and selection. Run from the public checkout with FFmpeg, Zstandard, patch and Python 3.12 available.

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with numpy==2.5.5 --with polars==2.2.0 python benchmarks/thrust-flight/pictured-retry/verify_retry.py /tmp/pictured-flight-retry
```
