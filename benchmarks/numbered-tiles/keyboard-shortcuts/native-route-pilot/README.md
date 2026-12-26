# A faster search for a sliding puzzle

The selected player took **63 slides and 25.6 seconds** on the known board. The candidate finished in **43 slides and 17.6 seconds**. Both started from the same camera picture and used the same first key. [Watch the side-by-side replay](https://lucronn.github.io/sdcp/#replay-b9f283ead7a5f102) · [Known-board scorecard](known.json)

On the previously unmeasured board, both players used **72 slides in 29.2 seconds**. The new-board search kept its existing 71-move plan at the first confirmed slide. These are the registered first attempts in the Mac organizer. [Unseen-board scorecard](unseen.json) · [Registration](registration.md)

| Board | Player | Verified slides | Pictured finish | Decisions | Slowest reply |
| --- | --- | ---: | ---: | ---: | ---: |
| Known · 982643 | Selected | 63 | 25.6 s | 449 | 59.6 ms |
| Known · 982643 | Candidate | 43 | 17.6 s | 449 | 46.7 ms |
| Unseen · 596243 | Selected | 72 | 29.2 s | 449 | 44.1 ms |
| Unseen · 596243 | Candidate | 72 | 29.2 s | 449 | 48.4 ms |

Each game ran for 90 seconds. The independent scorer accounted for all 1,796 camera frames per player, matched the legal swaps to accepted arrows, checked all 448 observed input receipts and checked that the solved board stayed solved. The notebooks received only the original game instructions and pictures. [Original archived games and digests](archives.json)

An independent search found a 41-move solution from the opening. After both players pressed Up, the shortest finish required 42 more moves. The candidate took exactly 42. [Verified shortest routes](known-minimum.json) · [Independent check](minimum.py)

## How the player changed

The player first learns whether the arrow moves a tile or the empty square from the next picture. Once that picture confirms the convention, it can try a shorter route. The optional native search counts how far tiles need to travel between rows and columns. It explores up to 250,000 board positions and keeps the previous plan unless it verifies a shorter route all the way to the goal. On the known board its first search replaced a plan of 82 remaining slides with 42. [Planner patch](planner.patch) · [Known-board decisions](known-trace.json) · [Unseen-board decisions](unseen-trace.json)

The candidate reproduced all 449 original decisions on each of its two game recordings. With its new library removed, it also reproduced all 449 decisions and 63 arrow presses from the selected player's earlier Linux recording. The rebuilt package passed 941 tests, including all 414 boards within seven slides of the goal. The later [Linux qualification](linux/) selected the candidate after it saved 12 slides on one unseen board and tied on the other. [Fallback replay](fallback.json) · [Rebuilt package](package.json)

## Reproduce

From this directory, use Python 3.12 with the [organizer dependencies](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Run `python reproduce.py known /tmp/fifteen-known` to download the originals, verify their digests, and score the pictures again. Repeat with `unseen` and a new empty destination. With Playwright Chromium and a C++17 compiler installed, add `--live` to play a fresh pair with the frozen participants. [Download the candidate and original games](https://github.com/lucronn/sdcp/releases/tag/fifteen-native-route-pilot) · [Registered issue](https://github.com/lucronn/sdcp/issues/281)
