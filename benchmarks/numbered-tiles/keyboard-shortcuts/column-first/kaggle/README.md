# Kaggle’s saved player on a new sliding puzzle

On a new 4×4 puzzle, both the previous release and the notebook downloaded from Kaggle finished in **50 slides and 20.2 s**. The new board could be solved in **48 slides**. Both players pressed Down first. From there, **49 more slides** were necessary, and that is exactly what both used. [Watch the two original Linux cameras](https://lucronn.github.io/sdcp/#replay-18f3a677fe1e2ff4) · [New-board measurements](unseen.json)

On the earlier 71-move puzzle, the Kaggle copy and the selected release both finished in **63 moves and 25.4 s**. They matched **449/449 decisions**, **1,796/1,796 pictures** and **448/448** input acknowledgments on the same game frames. [Known-board scorecard](known.json) · [Earlier 71-to-63 result](../)

On the new board the saved player checked 4 possible column-first routes and kept its original route each time. A separate replay on Mac reproduced 449 recorded actions and followed every compared path to the solved board. [Route decisions](unseen-route.json) · [Replay code](../trace.py)

| Board and player | Verified slides | Pictured finish | Decisions out of 449 | Clean input receipts out of 448 | Maximum reply |
| --- | ---: | ---: | ---: | ---: | ---: |
| Known · GitHub release | 63 | 25.4 s | 449 | 448 | 100.1 ms |
| Known · Kaggle save | 63 | 25.4 s | 449 | 448 | 107.2 ms |
| Unseen · Previous release | 50 | 20.2 s | 449 | 448 | 90.4 ms |
| Unseen · Kaggle save | 50 | 20.2 s | 449 | 448 | 89.2 ms |

Each pair started from the same photographed opening. The organizer ran each player separately for 90 game seconds, with a decision every four frames. An independent reader labeled the tiles from a separately recorded solved board, checked each adjacent swap against the accepted arrow, and looked for a solved board that stayed solved. The earlier release used the row-first planner. The selected release can also check a column-first route after eight confirmed slides. Earlier tests used seed 418937 on a 3×3 board. This was its first registered 4×4 game. [Frozen protocol](registration.md) · [Original game files and digests](evidence.json) · [Paired run](https://github.com/lucronn/sdcp/actions/runs/51989281869)

## What the first key cost

I checked the opening after the live games. An independent solver tried increasing path lengths, skipping immediate reversals and pruning only when the total distance each numbered tile still had to travel exceeded the slides left. A separate Python program checked each returned path and compared the solver with exact breadth-first distances on **414** short positions. On the recorded board, Up or Right could finish in 48 total slides under the actual tile-moving convention. Down or Left could finish in 48 under the opposite convention. Every key had a 50-slide worst case across the two possibilities. The player learned which convention was active from the first photographed slide. [Verified shortest paths for both conventions](distance.json) · [Independent solver](shortest.cpp) · [Verification code](distance.py)

## What Kaggle returned

Private CPU version 1 finished with the competition attached and internet disabled. All 27 cell IDs, types and sources matched the upload. The returned file has 1,046,946 bytes and SHA-256 `1a815b4154c183657f4c0ec87f9356e48670ff628ec83ad20628440523dc4b03`. The hosted save wrote a one-row placeholder. The game results on this page come from the practice organizer. [Uploaded bytes](serialization.json) · [Kaggle receipt](hosted.json)

The returned player reproduced **1,347/1,347** original decisions on the three earlier Linux puzzles. The replay installed the six downloaded Linux libraries. This game mapped `mask_windows_v1.so`. All six loaded on x86-64 Ubuntu, and 6 matched the preceding Kaggle build byte for byte. In the live games, the normal notebook entry compiled its helpers when it started. [Library hashes](readers.json) · [Native replay](replay.json) · [Recount from archived inputs](originals.json)

| Original Linux board | Matching decisions | Camera frames | Accepted arrows | Original pictured finish |
| --- | ---: | ---: | ---: | ---: |
| development | 449 | 1,796 | 85 | 34.2 s |
| fresh-a | 449 | 1,796 | 58 | 23.4 s |
| fresh-b | 449 | 1,796 | 63 | 25.4 s |

## Reproduce

Use Python 3.12 and [the organizer dependencies](../../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). In this directory, `python verify.py unseen /tmp/saved-route-recount --rescore` downloads the original pair and rebuilds its score. Substitute `known` for the other recorded pair. On x86-64 Ubuntu, `python verify.py replay /tmp/saved-route-replay` runs the Kaggle-built libraries against all three original game records. For a new organizer run, install Playwright Chromium and omit `--rescore`. Supply a new work directory for each command. To repeat the shortest-path check with a C++17 compiler, run `python distance.py /tmp/saved-route-recount/evidence/trial-swaps.json /tmp/distances.json` after rescoring the unseen pair. [Source and original downloads](https://github.com/lucronn/sdcp/releases/tag/fifteen-column-route) · [Registered issue](https://github.com/lucronn/sdcp/issues/280)
