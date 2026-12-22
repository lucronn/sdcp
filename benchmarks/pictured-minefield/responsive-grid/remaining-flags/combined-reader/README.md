# The two wins with fewer square reads

This notebook puts the faster square reader into the player that already won both Mac boards. Replaying all the observed pictures and input receipts produced the same 598 moves and the same board and button readings. Each timing below is the median CPU time spent in the Minesweeper decisions across seven pairs of fresh processes. [Registered comparison](registration.md) · [All samples](mac-timings.json)

| Winning game | Earlier reader | Combined reader | Saved |
| --- | ---: | ---: | ---: |
| 459 pixels wide | 909 ms | 379 ms | 58.3% |
| 451 pixels wide | 782 ms | 334 ms | 57.3% |

On a new 437-pixel board both notebooks opened **78 of the 80 safe squares**, placed three flags and received all 299 turns. Among the 41 matching turns where the camera changed, median live response time fell from 17.7 to 10.7 ms. On 253 repeated pictures it went from 2.4 to 2.8 ms. The organizer supplied all 1,200 frames to both games. [Fresh result](fresh-game.json) · [Live response distributions](fresh-clock.json) · [Original final picture](fresh-finish.jpg)

The hints were spent. The pictured clues established 17 mines and left five undecided squares. Three different placements of the remaining three mines fit every visible number and the mine total. Every one of the five squares contained a mine in at least one placement. Both players waited. [Five squares and all three possible endings](last-clues.json)

The [download](https://github.com/lucronn/sdcp/releases/download/first-numbered-grid/combined-minefield-games.tar.zst) includes the two original Mac games on the new board, eight Ubuntu games from the mine-counter and flag-button comparisons, and the combined notebook and its rebuildable source. Running `python verify_games.py combined-minefield-games.tar.zst` checks the published checksum, rebuilds the notebook, scores the ten originals and reproduces the three possible endings. [Verifier](verify_games.py) · [Archive checksum](release-assets.json)
