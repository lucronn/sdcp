# Looking beyond the next six drops

The released four-in-a-row player looks six drops ahead. The revised player keeps that choice as a fallback. Once 18 discs are visible it also searches for a provable win or draw. It checks forced blocks, rejects moves that give the opponent an immediate winning square, and reuses positions reached through different move orders. The search stops after 6,000 visits on a decision. The camera, game rules and click handling are the same. [Frozen change](player.patch) · [Registered test](registration.md)

| Best available outcome | Previous player | Revised player |
| --- | ---: | ---: |
| First 48 positions | 46/48 | 48/48 |
| 192 additional positions | 181/192 | 192/192 |
| All positions | 227/240 | 240/240 |

Each position was reachable in legal alternating play. Every board had 8, 10 or 12 empty cells and multiple choices whose eventual results differed. Neither side could win on the next move. Any choice that preserved the best win, draw or loss counted. The first 48 were registered in advance. Four fresh seeds supplied the additional 192 after the player was frozen. On the first set the median Mac strategy time was 0.28 ms for the previous player and 0.38 ms for the revision. [All registered positions](positions.json) · [Player moves and timings](tactics.json) · [Additional boards and changed choices](extra.json)

In one position the previous move allowed a draw. Dropping into the second column instead guaranteed a win within nine individual drops including the first. In another, only the rightmost column earned a draw. The film draws both continuations with optimal replies after the first move, then shows the original pictures from both live games. [Watch the 19-second comparison](../../../media/practice-demos/disc-endgames/forced-win.mp4) · [Independent continuation records](proofs.json)

## What happened in live games?

Both players drew the full 42-disc board against the first external opponent at 8.6 game seconds. Both won against the second opponent at 3.35 seconds. All 29 drops per player matched accepted clicks and visible placements. All four runs delivered 149 turns, drew 600 frames and exported an unscored organizer row of 0.0. A separate search through 49 possible two-reply openings in baseline self-play found no position where the moves differed. No additional live round was claimed from that search. [Live game records](live.json) · [Original game cameras and receipts](https://github.com/lucronn/sdcp/releases/download/pictured-disc-endgames/four-original-games.tar.zst) · [Sparring course result](sparring-result.json)

## Released contest notebook

Both notebooks made all 596 identical moves on four official games on the Mac and again on Ubuntu. Every delivered camera hash matched within each host. The first Ubuntu setup stopped before any game because it lacked JPEG development headers. The corrected worker compiled all six helpers and passed 783 baseline and 787 revised package tests, four complete 30-second games per player, and both notebook save layouts. The exact revised player separately ran on Kaggle as a private CPU notebook with the official data. Its ordinary save returned one placeholder row. [Mac stock](mac-stock.json) · [Ubuntu stock and saves](ubuntu-stock.json) · [Kaggle receipt](kaggle-save.json) · [Kaggle output](kaggle-save.parquet) · [Two-referee Ubuntu reproduction](https://github.com/lucronn/sdcp/actions/runs/51550452737)

After selection, a fresh Ubuntu runner fetched the notebook through the normal public practice link, rebuilt it from the downloadable source, checked both save layouts and played all four official games for 30 seconds. All 596 scheduled replies arrived. [Practice entry rehearsal](https://github.com/lucronn/sdcp/actions/runs/51552081020) · [Organizer report](ubuntu-selected-entry.json)

## Reproduce

From this directory run `python3 verify.py` using Python 3.12 or later. It downloads the two frozen notebooks, verifies their identities, regenerates all 240 boards, and recomputes the choices and outcome of every legal root move using two distinct board representations. The player never receives either referee's results.

To audit the live games, extract the original camera archive. Run `python live.py EXTRACTED live-results.json` with Pillow and PyArrow. The checker reads the organizer clocks, click acknowledgments and rendered discs. Run `python film.py EXTRACTED replay.mp4` with Pillow and FFmpeg to regenerate the film. [Archive digest](archives.json) · [Downloadable notebook and source](https://github.com/lucronn/sdcp/releases/tag/pictured-disc-endgames) · [Tracking issue](https://github.com/lucronn/sdcp/issues/193)
