# Can a single picture hide a landing?

On [board U](../delayed-drop/placements.json) the previous player saw four orange cells land. They vanished for one picture as a cyan bar entered. The cells returned 50 ms later. At the next decision the player counted eight moving cells and waited 143 turns. This cost 28.6 seconds of a three-minute game.

## What the player can use

The [candidate](bar.patch) checks the supplied picture just before a complete horizontal bar first appears over the old pile. Require a supported four-cell descent after an accepted Down, no completed row and clear space beneath the entering bar. Retain the landing and bar colors with the first horizontal press for one decision. Require both receipts, held keys and release programs, four steady pictures of the bar one row lower in the same columns and the exact restored pile. Replan with the pending press counted. Wait if the destination changes, rotation is needed or the first step already covers the distance.

The [independent reader](measure_bar.py) checks the recordings without using the player's board estimate. On seven [earlier recordings](history.json) the two builds replayed 6,293 decisions each. Only U triggered the repair. At frame 1540 the new build sent Left a second time. Subsequent pictures in that archive still show the old player's game.

## First attempts on Ubuntu

The [previous practice build](https://github.com/lucronn/sdcp/releases/tag/delayed-drop) is labeled `selected` and the [candidate](package.json) is labeled `trial`. Contest selection is separate. Play U once per build, then report the six new boards X, Y, Z, AA, AB and AC separately. Each pair gets the same [seed and player inputs](protocol.json) at the start. Alternate which player runs first. Preserve all first games.

- Require every pair to have the same initial pictures, commands up to the first different decision and identical pictures through that decision. Count each restored pile from independent camera evidence.
- On U require the first change at frame 1540 and matching pictures through 1544. Require the accepted second Left, shifts at 1541 and 1545, the same bar visibly completing a row and the exact shifted remainder. Require zero initial waits versus 143. Require at least seven rows and 32 placements, improving both counts over the paired control.
- Require no earlier loss on any board and no decrease in total rows or placements across the six fresh boards. Report how often the rule actually fires. A tie without a trigger provides a regression check.
- Require 180 game seconds, 3,600 rendered frames, 3,596 delivered pictures, 899 decisions and 898 observable receipts in every game. Require no timeouts, action or agent errors, replacements, drops, refusals, missing frames or unverified clears. Use the [existing counter](../entry-frame/score.py). If the incomplete row-zero picture prevents reconstruction of the diagnostic bar clear, retain the failed check and require the [independent continuous track](measure_bar.py) at that exact clear frame and matching total. Leave all other failures in the count. Count placements from the final visible fixed cells plus the cells removed by clears, divided by four. Require complete placement evidence.
- Verify the installed notebook on each recording and run the [paired checks](results.py). Require the alternate layout and the previous other-game controls to match before applying this change in development.

The practice gateway reports a null raw score and writes 0.0 in the score column. All row and piece totals here are camera measurements.
