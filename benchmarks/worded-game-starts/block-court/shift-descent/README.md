# Two keys in one Tetris decision

The released player uses one four-frame decision to press Right or Down. I tested whether it could do both when the camera showed two clear rows below the remaining approach. On board A, both players started from the same 112 game pictures. At six seconds the horizontal bar had moved one square right in each run. The trial was also one square lower. [Watch the two original cameras](../../../../media/practice-demos/paired-block-moves/one-decision.mp4) · [Frame-by-frame positions](results.json)

| 60-second board | Released lines | Trial lines | Released pieces | Trial pieces | Two-key requests |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · 1024 × 768 | 3 | 2 | 14 | 14 | 31 |
| C · 960 × 760 | 1 | 0 | 13 | 14 | 37 |

Each player answered all 299 requests on each board. The trial missed the minimum row requirement on both. The game also draws a score and a row total. The scorer independently reconstructed every landing from consecutive game pictures. The original counters are shown below.

![Original counters at the end of the four games](final-counters.png)

On board A the trial sent a fourth Right after the third had been accepted but before it appeared on screen. The bar passed its destination. The original player settled that second piece at 8.85 seconds and the trial took 10.20 seconds. The correction kept track of the outstanding tap and landed the same bar at 8.40 seconds. It cleared 8 rows against 6 on the two comparison boards C and D. [Watch the correction and check all three boards](pending-shifts/README.md) · [Experiment issue](https://github.com/lucronn/sdcp/issues/202)

## Reproduce the comparison

Download the [released notebook](https://github.com/lucronn/sdcp/releases/download/camera-road-margins/sdcp-contest.ipynb) and run `python rebuild.py sdcp-contest.ipynb candidate.ipynb`. The rebuilt notebook must match the [frozen SHA-256](notebooks.json). To repeat the games, prepare the A and C registries with the [original kit builder](../prepare_kits.py) and pass both notebooks and kit directories to [run_games.py](run_games.py).

Run `python audit.py --check` with NumPy and Pillow to validate the published counts, original JPEGs, organizer receipts and the first decision where the players differed. The source suite passed 807 tests and the boundary cases passed four. Both planners made the same 899 decisions on a separate plain board. [Source suite](source-tests.txt) · [Boundary tests](test_pair.py) · [Plain-board comparison](plain-replay.json)

| Original game archive | Released player | Two-key trial |
| --- | --- | --- |
| A | [Release camera and receipts](a-release/game.tar.xz) | [Trial camera and receipts](a-candidate/game.tar.xz) |
| C | [Release camera and receipts](c-release/game.tar.xz) | [Trial camera and receipts](c-candidate/game.tar.xz) |
