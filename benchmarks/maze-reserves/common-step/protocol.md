# A step that works on both paths

When I waited for the next picture on four [earlier practice boards](../harvest-step/fresh-boards.md), I saw 90 opportunities where every shortest path started with the same key. I found **149 more** where at least one possible flower position had two equally short routes. One key still moved me closer in every case. The earlier player chose it a turn later 132 of those 149 times. I counted these from the recorded boards and counters before the player's memory checks. [Counts](earlier.json) · [Method](earlier.py)

I took the [earlier paired step](../../maze-flower-approach/shared-arrow/) and its [landing check](../../maze-flower-approach/shared-arrow/pictured-landings/) and changed how the player handles a fork. I consider the flower on its square and every open neighbor. I remove the stairs from the walk. I try each ordinary arrow from the planned intermediate square. I can send it early if it reduces every distance by one, even if other paths also work. A separate checker starts at the possible flower positions and walks backward. [Player](approach.patch) · [Independent check](route_check.py)

The active player still needs a first-attempt approach, a clear target, at least ten charge, an ordinary first step, the original board and counters, and an on-time acknowledgment. It checks the pictured intermediate square and debit, then the second square and debit or the extra food and charge. If a picture or receipt disagrees, it stops the sequence. The trial also covers single-route cases. The score comparison measures the whole change.

## First games

- Run the [selected notebook](../../falling-blocks/first-shift/selection.json) and the [trial](candidate.json) once each on December 11–14, 2035. These are new Blarglike date layouts. Give each player four game minutes on its own native Ubuntu host with the existing 900-second practice allowance. Keep all first outcomes. Retry setup only when play has yet to begin. [Schedule](series.json)
- Require the same seed and opening inside each pair, four distinct boards, all 102 kit files, seven libraries and 1,067 installed tests for the selection and 1,076 for the trial. Require all 4,800 frames per game, 1,199 replayed commands and 1,198 clean following receipts. Compare camera hashes through each first change.
- Verify every early arrow with the backward search. Count tied and unique approaches and check each landing or harvest. Compare the first time the players reach their lower peak and the best visible score over all attempts. The game scores food multiplied by floor.
- To advance, require all checks, a verified early step with a tied route, at least one higher peak and no lower peaks. Qualification for the selected notebook is a separate step.
