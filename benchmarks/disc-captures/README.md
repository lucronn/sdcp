# From 598 passes to three wins

The [previous contest notebook](../direction-sentences/README.md) skipped all 598 decisions when I replayed two recorded openings. Each board had four legal first moves. A separate [practice experiment](../disc-placement/fixed-depth/lookahead/README.md) already knew how to count and flip discs. I put that reader into the contest notebook, then tested two searches behind the same camera and controls. [Replay of the previous release](parent-checks.json) · [Watch the first fixed-depth pair](../../media/practice-demos/disc-captures/reversi.mp4)

## Five paired games

SDCP played black. Each score counts black and white discs on the last verified board. These are local SDK 1.3 practice games. The organizer supplied no scoring rule for the two fixtures. [Selection criteria](freeze.json) · [Paired results](comparison.json) · [Cameras and input receipts](cameras.tar.xz)

| Public opponent | 45,000 nodes | 450,000 nodes |
| --- | ---: | ---: |
| fuyu77, full window | **60–4** | **53–11** |
| trineutron, original seed | 31–33 | **47–17** |
| trineutron, second published seed | 16–48 | 24–40 |
| trineutron, new seed A | 16–48 | **54–10** |
| trineutron, new seed B | 19–45 | 28–36 |

The revised search won **3 of 5**. The reference won **1 of 5**. Across the four fixed-depth games black went from 92 discs behind to 50 ahead in total. On the two new seeds alone it went from 58 behind to 36 ahead. The first opponent took seven more discs from the revised search. I used the [registered versions](../disc-placement/courses.json) of [fuyu77/reversi](https://github.com/fuyu77/reversi/tree/772836a7e54d3f34c1029fdcd2a5696c6f968452) and [trineutron/othello](https://github.com/trineutron/othello/tree/0a65f3838de0accf130400272d35093279cd9352). The latter predates a timed version that had restarted under the organizer.

Each minute supplied 1,196 camera frames, 299 requests and 298 following receipts. Across ten games the independent [referee](live.py) matched every one of 308 black placements and all 600 moves to legal changes in the pictures. Every game ended with neither side able to move. No input was rejected or dropped. The longest reply took 41.659 ms for the reference and 120.038 ms for the challenger. [Original checker](../disc-placement/assess.py) · [Decision replay](trial-replay.json)

## What changed

The [reader](disc_board.py) requires the rules and assigned color, checks all 64 cells and waits for a picture that can legally follow the last move. It withheld every placement on the cropped board. The first version misread “black or white” and “black and white” as explicit assignments. I fixed both and tested waiting as white, conflicting rules, repeated pictures, impossible changes and the Python fallback. [First failure](ambiguous-before.json) · [Revised checks](trial-checks.json)

The [new search](disc_search.c) tries promising replies first, checks whether alternatives can beat the current best and gives more weight to secure edge discs. It can spend up to ten times as many nodes as the [reference](reference.c). The comparison measures those changes together. On 30 previously recorded positions, planning alone took a median 29.213 ms and a maximum 48.962 ms. [Per-decision measurements](planning.json)

In both losses, both sides chose optimal moves for the last 12 empty squares. Working backward, I found an earlier choice that cost a game. On new seed B, H3 led to a forced loss by eight. B2 could win by two. The [independent solver](exact.c) checked 82 late choices against a second implementation. [Turning points](turning.json) · [Next experiment](https://github.com/lucronn/sdcp/issues/369)

## Notebook checks

The old installed builder left out the disc module. I updated the local build harness to include the added modules and compared the generated cells with the actual candidate. Both players then passed 1,112 installed tests each. The selected player matched all 596 pictures and actions on four starter games. Kaggle saved the private offline CPU notebook with 36 matching cells and eight compiled helpers. I downloaded it, compiled the helper sources locally and replayed all 1,495 actions on its five games. Every action matched. [Build](build.json) · [Tests](selection.json) · [Starters](stock-comparison.json) · [Kaggle receipt](hosted.json) · [Downloaded player](download.json) · [Issue 368](https://github.com/lucronn/sdcp/issues/368)

## Reproduce

Run here with Python 3.12, the API 1.3 organizer kit in `KIT`, the [extracted source](https://github.com/lucronn/sdcp/releases/download/bar-redraw/practice-source.tar.gz) in `SOURCE` and the practice dependencies. The [earlier setup](../direction-sentences/README.md) explains how to restore the parent. Use a C compiler and FFmpeg for the replay and movie.

```sh
python -B ../notebook-receipts/rebuild.py "$SOURCE" "$KIT" .. builds
python -B ../direction-sentences/build_legends.py builds/receipts/sdcp-contest.ipynb "$SOURCE" "$KIT" .. parent
python -I -B build_discs.py parent/sdcp-contest.ipynb "$SOURCE" "$KIT" .. baseline --reference
python -I -B build_discs.py parent/sdcp-contest.ipynb "$SOURCE" "$KIT" .. trial
tar -xf cameras.tar.xz
python -I -B compare.py freeze.json pairs checked.json
python -I -B replay.py baseline "$KIT" .. freeze.json pairs baseline/sdcp-contest.ipynb baseline-check.json
python -I -B replay.py trial "$KIT" .. freeze.json pairs trial/sdcp-contest.ipynb trial-check.json
cc -std=c11 -O3 -fPIC -shared disc_search.c -o disc_search_v1.so
python -I -B test_search.py disc_search_v1.so --positions ../disc-placement/fixed-depth/lookahead/mac-original.json
cc -std=c11 -O3 -fPIC -shared exact.c -o exact.so
python -B turning.py pairs/trial/fresh/result.json pairs/trial/holdout2/result.json late.json
python -B film.py pairs ../.. paired.mp4
```

The archive contains the actual game packets, JPEGs, input logs, result cards and organizer receipts. The movie shows the original two boards on the same clock with pauses at the turning points. Timing, compiler output and encoded movie hashes can vary across machines.
