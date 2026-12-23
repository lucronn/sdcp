# Where 30 game seconds go on Linux

On x86-64 Ubuntu, 30 seconds of maze play took **61.9 real seconds**. The organizer spent **51.1 seconds waiting for Chromium to deliver pictures**. Switching off Chrome’s frame-rate limit took 63.4 seconds. Across 16 runs of the maze and the space game, all 4,768 paired camera pictures matched. The new setting missed the 10% speed target in both games on both hosts. [Both hosts’ clocks and verified controls](https://github.com/lucronn/sdcp/tree/main/benchmarks/maze-control-clock/frame-pacing) · [Original cameras and run records](https://github.com/lucronn/sdcp/releases/tag/stock-game-frame-pacing) [Watch both games](two-game-clocks.mp4#t=0.1)

Each row shows the original launch followed by the same browser with the switch. The trial went second in pair A and first in pair B. The organizer’s clock excludes loading. Both settings used the same browser executable, software renderer, game date, player notebook and other launch flags within each host.

| Linux CPU | Game | Pair A | Pair B |
| --- | --- | ---: | ---: |
| x86-64 | Blarglike | 61.9 → 63.4 s | 61.7 → 63.1 s |
| x86-64 | Asteroid Capitalist | 59.0 → 59.0 s | 59.0 → 59.3 s |
| ARM64 | Blarglike | 50.8 → 47.3 s | 50.6 → 47.9 s |
| ARM64 | Asteroid Capitalist | 50.7 → 53.6 s | 50.5 → 53.6 s |

Each of the 16 games drew 600 frames and applied 149 decisions. All 1,192 paired controls and held states agreed. The game applied every mutually acknowledged input at the same game frame. Both maze players showed 20 points. Both space players showed $540 and eight ships. The organizer supplied no raw scores and saved 0.0.

On the first stock x86-64 run of Asteroid Capitalist, the organizer waited 41.5 of 59.0 real seconds for pictures. The median gap from the end of the requested picture to the beginning of the decision request was 116 ms. The median from request to reply was 5.4 ms. In all 2,384 observations, the browser had already finished drawing the following game frame before the request began. These timestamps come from the practice gateway and the rendered frame trace. [x86-64 measurements](x86_64.json) · [ARM64 measurements](aarch64.json) · [x86-64 frame intervals](x86_64-details.json) · [ARM64 frame intervals](aarch64-details.json)

## Download and verify the recordings

The two original archives totaled **222.1 MB**. All 920 distinct JPEGs occurred on both hosts. Storing each photograph once and ordering the pictures by first appearance reduced the combined download to **45.8 MB**. After extraction, every one of the 1,988 original file paths contained the original bytes. Shared pictures also use one copy on disk. [Download both native recordings](https://github.com/lucronn/sdcp/releases/download/stock-game-frame-pacing/stock-game-cameras.tar.zst) · [Archive identities and sizes](archives.json)

With the pinned practice dependencies installed, run `python restore.py CACHE_DIRECTORY` from this folder. It stages the released notebook, verifies the archive, opens the original Parquet rows and reproduces both timing reports. [Registered criteria](registration.md) · [Native game run](https://github.com/lucronn/sdcp/actions/runs/51243948292)

A fresh Ubuntu job downloaded the combined public archive and independently reproduced both hosts’ clocks, control matches, camera differences and request timing distributions. [Public archive restoration](https://github.com/lucronn/sdcp/actions/runs/51246212783)
